import logging
import os
import tempfile
os.environ['BASIL_TESTING'] = "True"

import pytest
import string
import random
from api import api
from component_fixtures import make_component_fixture
from db import db_orm
from db.models.api_sw_requirement import ApiSwRequirementModel
from db.models.db_base import Base
import db.models.init_db as init_db
from db.models.sw_requirement import SwRequirementModel
from db.models.user import UserModel

logger = logging.getLogger(__name__)

DB_NAME = 'test'

UT_USER_NAME = 'ut_user_name'
UT_USER_EMAIL = 'ut_user_email'
UT_USER_PASSWORD = 'ut_user_password'

UT_READER_USER_NAME = 'ut_reader_name'
UT_READER_USER_EMAIL = 'ut_reader_email'
UT_READER_USER_PASSWORD = 'ut_reader_password'

UT_GUEST_USER_NAME = 'ut_guest_name'
UT_GUEST_USER_EMAIL = 'ut_guest_email'
UT_GUEST_USER_PASSWORD = 'ut_guest_password'

UT_USER_ROLE = 'USER'
UT_GUEST_USER_ROLE = 'GUEST'


class Utilities:
    @staticmethod
    def generate_random_hex_string8():
        return ''.join(random.choices(string.hexdigits, k=8))


@pytest.fixture
def utilities(scope="session", autouse=True):
    return Utilities


@pytest.fixture(scope="module")
def client():
    with api.app.test_client() as client:
        yield client


@pytest.fixture(scope="module", autouse=True)
def client_db():
    init_db.initialization(db_name=DB_NAME)
    dbi = db_orm.DbInterface(DB_NAME)

    yield dbi

    try:
        dbi.session.rollback()
    except Exception as e:
        logging.error(f"Exception: {e}")

    dbi.close()
    Base.metadata.drop_all(bind=dbi.engine)


@pytest.fixture(scope="module")
def ut_user_db(client_db):
    dbi = db_orm.DbInterface(DB_NAME)

    # add user for unit testing
    ut_test_user = UserModel(UT_USER_NAME, UT_USER_EMAIL, UT_USER_PASSWORD, UT_USER_ROLE)
    dbi.session.add(ut_test_user)
    dbi.session.commit()

    yield ut_test_user


@pytest.fixture(scope="module")
def ut_reader_user_db(client_db):
    dbi = db_orm.DbInterface(DB_NAME)

    # add user who read items
    ut_test_user = UserModel(UT_READER_USER_NAME, UT_READER_USER_EMAIL, UT_READER_USER_PASSWORD, UT_USER_ROLE)
    dbi.session.add(ut_test_user)
    dbi.session.commit()

    yield ut_test_user


@pytest.fixture(scope="module")
def ut_guest_user_db(client_db):
    dbi = db_orm.DbInterface(DB_NAME)

    ut_guest_user = UserModel(
        UT_GUEST_USER_NAME, UT_GUEST_USER_EMAIL, UT_GUEST_USER_PASSWORD, UT_GUEST_USER_ROLE
    )
    dbi.session.add(ut_guest_user)
    dbi.session.commit()

    yield ut_guest_user


class AuthActions(object):
    def __init__(self, client):
        self._client = client

    def login(self, email=UT_USER_EMAIL, password=UT_USER_PASSWORD):
        return self._client.post(
            '/user/login',
            json={'email': email, 'password': password}
        )


@pytest.fixture(scope="module")
def user_authentication(client, ut_user_db):
    authentication = AuthActions(client)
    login_response = authentication.login()

    return login_response


@pytest.fixture(scope="module")
def reader_authentication(client, ut_reader_user_db):
    authentication = AuthActions(client)
    login_response = authentication.login(email=UT_READER_USER_EMAIL, password=UT_READER_USER_PASSWORD)

    return login_response


@pytest.fixture(scope="module")
def guest_authentication(client, ut_guest_user_db):
    authentication = AuthActions(client)
    return authentication.login(email=UT_GUEST_USER_EMAIL, password=UT_GUEST_USER_PASSWORD)


@pytest.fixture(scope="module")
def ut_user_files_dir(ut_user_db):
    """Ensure the UT user has a clean user-files directory for this test."""
    import shutil
    from user_files_test_helpers import user_files_dir

    base = user_files_dir(ut_user_db.id)
    os.makedirs(base, exist_ok=True)
    before = set(os.listdir(base))
    yield base
    after = set(os.listdir(base))
    for name in after - before:
        p = os.path.join(base, name)
        if os.path.isfile(p):
            os.remove(p)
        elif os.path.isdir(p):
            shutil.rmtree(p)


@pytest.fixture()
def api_sr_db(client_db, ut_user_db, utilities):
    """ Create Api with one mapped section """

    user = client_db.session.query(UserModel).filter(UserModel.email == UT_USER_EMAIL).one()
    section = 'This section has mapping.'
    raw_mapped_spec = (
        f'BASIL UT: {section} This section is to be mapped. Used for /comments.'
    )

    raw_spec = tempfile.NamedTemporaryFile(mode="w", delete=False)
    raw_spec.write(raw_mapped_spec)
    raw_spec.close()

    ut_api = make_component_fixture('ut_api#' + utilities.generate_random_hex_string8(),
                                    'ut_api_library', 'v1.0.0', raw_spec.name,
                                    'ut_api_category', utilities.generate_random_hex_string8(), raw_spec.name + 'impl',
                                    0, 42,
                                    'ut_api_tags', user)
    ut_sw_requirement = SwRequirementModel(f'SW req #{utilities.generate_random_hex_string8()}',
                                           'SW shall work as well as possible.', user)
    ut_api_requirement_mapping = ApiSwRequirementModel(ut_api, ut_sw_requirement, section,
                                                       raw_mapped_spec.find(section),
                                                       0, user)

    client_db.session.add(ut_api)
    client_db.session.add(ut_sw_requirement)
    client_db.session.add(ut_api_requirement_mapping)
    client_db.session.commit()

    yield ut_api_requirement_mapping

    if os.path.isfile(raw_spec.name):
        os.remove(raw_spec.name)
