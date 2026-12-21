"""Native component and root API input/concurrency acceptance."""
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from threading import Barrier
from uuid import uuid4

import pytest

from api import api as api_module
from db.models.document import DocumentModel
from db.models.justification import JustificationModel
from db.models.sw_requirement import SwRequirementModel
from db.models.test_case import TestCaseModel as CaseModel
from db.models.test_specification import TestSpecificationModel as SpecificationModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.user import UserModel


def _auth(authentication):
    return {"user-id": authentication.json["id"], "token": authentication.json["token"]}


def _payload(authentication):
    return {**_auth(authentication), "action": "add", "api": "Native " + uuid4().hex,
            "library": "railway", "library-version": "1", "category": "test", "tags": "",
            "implementation-file": "", "implementation-file-from-row": 0, "implementation-file-to-row": 0}


def _component(client, authentication):
    response = client.post("/apis", json=_payload(authentication))
    assert response.status_code == HTTPStatus.CREATED
    return response.json["id"]


def test_component_creation_is_rootless_and_omits_retired_source_field(client, user_authentication):
    component_id = _component(client, user_authentication)
    roots = client.get("/mapping/roots", query_string={**_auth(user_authentication), "api-id": component_id})
    assert roots.status_code == HTTPStatus.OK and roots.json == []
    listed = client.get("/apis", query_string={"field1": "id", "filter1": component_id})
    assert "raw_specification_url" not in listed.json["apis"][0]
    matrix = client.get("/mapping/root/specifications", query_string={
        **_auth(user_authentication), "api-id": component_id,
    })
    assert matrix.json["roots"] == [] and matrix.json["total_coverage"] == 0


@pytest.mark.parametrize("field", ["raw-specification-url", "raw_specification_url"])
@pytest.mark.parametrize("method", ["POST", "PUT"])
def test_component_api_rejects_retired_source_writes(
    client, user_authentication, field, method
):
    payload = _payload(user_authentication)
    if method == "PUT":
        payload["api-id"] = _component(client, user_authentication)
        payload["default-view"] = "sw-requirements"
    payload[field] = "https://example.test/source.txt"
    assert client.open("/apis", method=method, json=payload).status_code == HTTPStatus.BAD_REQUEST


@pytest.mark.parametrize("field", ["api-id", "root-id", "snippet-id", "work-item-id", "offset", "order-index"])
@pytest.mark.parametrize("value", [True, -1, 1.5, "1.5", "invalid", [], {}])
def test_root_api_rejects_invalid_integer_inputs_without_database_writes(
    client, client_db, user_authentication, field, value
):
    component_id = _component(client, user_authentication)
    payload = {**_auth(user_authentication), "api-id": component_id, "work-item-type": "document",
               "work-item": {"title": "Source", "description": "Validation", "document-type": "file",
                             "spdx-relation": "", "url": "/tmp/source.txt"}, field: value}
    response = client.post("/mapping/roots", json=payload)
    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert client_db.session.query(TraceabilityRootModel).filter_by(api_id=component_id).count() == 0


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "invalid", [], {}])
def test_root_api_rejects_invalid_revision_inputs(client, user_authentication, value):
    component_id = _component(client, user_authentication)
    response = client.post("/mapping/roots", json={
        **_auth(user_authentication), "api-id": component_id, "work-item-type": "document",
        "work-item-version": value,
        "work-item": {"title": "Source", "description": "Validation", "document-type": "file",
                      "spdx-relation": "", "url": "/tmp/source.txt"},
    })
    assert response.status_code == HTTPStatus.BAD_REQUEST


def test_concurrent_duplicate_latest_root_creation_returns_created_and_conflict(
    client, client_db, user_authentication, tmp_path
):
    component_id = _component(client, user_authentication)
    user = client_db.session.get(UserModel, user_authentication.json["id"])
    source = tmp_path / "concurrent.txt"
    source.write_text("Railway braking supervision.")
    document = DocumentModel("Concurrent source", "Root race test", "file", "", str(source), "", 0, 1, user)
    client_db.session.add(document)
    client_db.session.commit()
    payload = {**_auth(user_authentication), "api-id": component_id,
               "work-item-type": "document", "work-item-id": document.id}
    barrier = Barrier(2)

    def create():
        with api_module.app.test_client() as isolated_client:
            barrier.wait(timeout=10)
            return isolated_client.post("/mapping/roots", json=payload).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        statuses = list(workers.map(lambda _: create(), range(2)))
    assert sorted(statuses) == [HTTPStatus.CREATED, HTTPStatus.CONFLICT]
    client_db.session.expire_all()
    assert client_db.session.query(TraceabilityRootModel).filter_by(api_id=component_id).count() == 1


def test_root_preflight_does_not_require_a_json_request_body(client):
    response = client.options("/mapping/roots", headers={
        "Origin": "http://localhost:9000", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == HTTPStatus.OK


@pytest.mark.parametrize("item_type", [
    "document", "sw-requirement", "test-specification", "test-case", "justification",
])
def test_every_root_type_supports_owner_crud_and_rejects_other_actors(
    client, client_db, user_authentication, reader_authentication, guest_authentication, tmp_path, item_type
):
    component_id = _component(client, user_authentication)
    user = client_db.session.get(UserModel, user_authentication.json["id"])
    source = tmp_path / "root-type.txt"
    source.write_text("Railway braking supervision.")
    factories = {
        "document": lambda: DocumentModel("Source", "Railway", "file", "", str(source), "", 0, 1, user),
        "sw-requirement": lambda: SwRequirementModel("Stopping margin", "Apply emergency braking.", user),
        "test-specification": lambda: SpecificationModel("Braking test", "Train configured", "Brake", "Stops", user),
        "test-case": lambda: CaseModel("", "", "Brake intervention", "Check braking.", user),
        "justification": lambda: JustificationModel("Independent braking analysis.", user),
    }
    item = factories[item_type]()
    client_db.session.add(item)
    client_db.session.commit()
    payload = {"api-id": component_id, "work-item-type": item_type,
               "work-item-id": item.id, "work-item-version": 1}
    created = client.post("/mapping/roots", json={**_auth(user_authentication), **payload})
    assert created.status_code == HTTPStatus.CREATED
    root_id = created.json["id"]
    for actor in ({}, _auth(reader_authentication), _auth(guest_authentication)):
        read = client.get("/mapping/roots", query_string={**actor, "api-id": component_id})
        assert read.status_code == HTTPStatus.OK
        assert read.json[0]["available"] is True
        for method in ("POST", "PUT", "DELETE"):
            rejected = client.open("/mapping/roots", method=method, json={
                **actor, **payload, "root-id": root_id, "order-index": 99,
            })
            assert rejected.status_code == HTTPStatus.UNAUTHORIZED
    client_db.session.expire_all()
    assert client_db.session.get(TraceabilityRootModel, root_id).order_index == 0
    updated = client.put("/mapping/roots", json={
        **_auth(user_authentication), "api-id": component_id, "root-id": root_id,
        "work-item-version": "latest", "order-index": 2,
    })
    assert updated.status_code == HTTPStatus.OK
    assert updated.json["work_item_version"] is None and updated.json["order_index"] == 2
    assert client.delete("/mapping/roots", json={
        **_auth(user_authentication), "api-id": component_id, "root-id": root_id,
    }).status_code == HTTPStatus.OK


@pytest.mark.parametrize("endpoint", [
    "/mapping/roots/specification", "/mapping/roots/snippets",
    "/mapping/root/specifications", "/mapping/root/dynamic-view",
])
def test_unknown_or_foreign_root_does_not_return_a_different_document(
    client, user_authentication, endpoint
):
    component_id = _component(client, user_authentication)
    response = client.get(endpoint, query_string={
        **_auth(user_authentication), "api-id": component_id, "root-id": 999999999,
    })
    assert response.status_code == HTTPStatus.NOT_FOUND
