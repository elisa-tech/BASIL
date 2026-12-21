"""PostgreSQL startup races, reset boundaries and transactional recovery."""
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

import psycopg2
from psycopg2 import sql
import pytest
from sqlalchemy import inspect, text

from db import db_orm
from db.models.db_base import Base
from db.models import init_db


@pytest.fixture
def isolated_database():
    name = "startup_" + uuid4().hex
    yield name
    connection = psycopg2.connect(
        dbname="postgres", user=db_orm.DbInterface.DB_USER,
        password=db_orm.DbInterface.DB_PASSWORD, host="localhost",
        port=db_orm.DbInterface.DB_PORT,
    )
    connection.autocommit = True
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
    finally:
        connection.close()


def redirect_test_database(monkeypatch, name):
    interface = db_orm.DbInterface
    monkeypatch.setattr(init_db.db_orm, "DbInterface", lambda *args, **kwargs: interface(name))
    return interface


@pytest.mark.parametrize("test_mode", [False, True], ids=["fresh-database", "existing-test-data"])
def test_concurrent_worker_initialization(isolated_database, tmp_path, monkeypatch, test_mode):
    name = isolated_database
    if test_mode:
        interface = redirect_test_database(monkeypatch, name)
        init_db.initialization("test")
        dbi = interface(name)
        try:
            dbi.session.execute(text("CREATE TABLE startup_marker (id INTEGER PRIMARY KEY)"))
            dbi.session.execute(text("INSERT INTO startup_marker VALUES (42)"))
            dbi.session.commit()
        finally:
            dbi.close()
    worker = """
from pathlib import Path
import sys
import time
from db import db_orm
from db.models import init_db

name, directory, number, mode = sys.argv[1:]
directory = Path(directory)
interface = db_orm.DbInterface
if mode == "test":
    init_db.db_orm.DbInterface = lambda *args, **kwargs: interface(name)
original = init_db.Base.metadata.create_all
def slower_create(*args, **kwargs):
    time.sleep(0.2)
    return original(*args, **kwargs)
init_db.Base.metadata.create_all = slower_create
(directory / ("ready-" + number)).touch()
deadline = time.monotonic() + 30
while not (directory / "start").exists():
    if time.monotonic() > deadline:
        raise TimeoutError("Worker start barrier timed out")
    time.sleep(0.02)
init_db.initialization("test" if mode == "test" else name, reset=False)
"""
    processes = []
    try:
        for number in range(4):
            processes.append(subprocess.Popen(
                [sys.executable, "-c", worker, name, str(tmp_path), str(number),
                 "test" if test_mode else "production"],
                cwd=Path(__file__).resolve().parents[2], env=os.environ.copy(),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            ))
        deadline = time.monotonic() + 30
        while len(list(tmp_path.glob("ready-*"))) != 4:
            assert all(p.poll() is None for p in processes), "Worker failed before barrier"
            assert time.monotonic() < deadline, "Workers did not reach start barrier"
            time.sleep(0.02)
        (tmp_path / "start").touch()
        results = [(p, p.communicate(timeout=60)) for p in processes]
        assert all(p.returncode == 0 for p, _ in results), results
        dbi = (interface if test_mode else db_orm.DbInterface)(name)
        try:
            assert set(Base.metadata.tables) <= set(inspect(dbi.engine).get_table_names())
            assert dbi.session.execute(text("SELECT count(*) FROM users WHERE email = 'admin'")).scalar_one() == 1
            if test_mode:
                assert dbi.session.execute(text("SELECT id FROM startup_marker")).scalar_one() == 42
                assert dbi.session.execute(text(
                    "SELECT count(*) FROM users WHERE email IN ('dummy_user', 'dummy_guest')"
                )).scalar_one() == 2
        finally:
            dbi.close()
    finally:
        for process in processes:
            if process.poll() is None:
                process.kill()
            process.communicate()


def test_failed_initialization_rolls_back_and_can_retry(isolated_database, monkeypatch):
    original = Base.metadata.create_all

    def fail_after_ddl(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("Injected schema failure")

    with monkeypatch.context() as patch:
        patch.setattr(Base.metadata, "create_all", fail_after_ddl)
        with pytest.raises(RuntimeError, match="Injected schema failure"):
            init_db.initialization(isolated_database)
    dbi = db_orm.DbInterface(isolated_database)
    try:
        assert inspect(dbi.engine).get_table_names() == []
    finally:
        dbi.close()
    init_db.initialization(isolated_database)
    dbi = db_orm.DbInterface(isolated_database)
    try:
        assert dbi.session.execute(text("SELECT count(*) FROM users")).scalar_one() == 1
    finally:
        dbi.close()


def test_explicit_test_reset_still_removes_previous_data(isolated_database, monkeypatch):
    interface = redirect_test_database(monkeypatch, isolated_database)
    init_db.initialization("test")
    dbi = interface(isolated_database)
    try:
        dbi.session.execute(text("UPDATE users SET username = 'changed' WHERE email = 'dummy_user'"))
        dbi.session.commit()
    finally:
        dbi.close()
    init_db.initialization("test", reset=False)
    dbi = interface(isolated_database)
    try:
        assert dbi.session.execute(text(
            "SELECT username FROM users WHERE email = 'dummy_user'"
        )).scalar_one() == "changed"
    finally:
        dbi.close()
    init_db.initialization("test")
    dbi = interface(isolated_database)
    try:
        assert dbi.session.execute(text(
            "SELECT username FROM users WHERE email = 'dummy_user'"
        )).scalar_one() == "dummy_user"
    finally:
        dbi.close()
