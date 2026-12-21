"""Component authorization acceptance for root and snippet operations."""
from http import HTTPStatus

import pytest

from db.models.api import ApiModel
from db.models.document import DocumentModel
from db.models.sw_requirement import SwRequirementModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.traceability_snippet import TraceabilitySnippetHistoryModel, TraceabilitySnippetModel
from db.models.user import UserModel


def _auth(authentication):
    return {"user-id": authentication.json["id"], "token": authentication.json["token"]}


def _context(client, client_db, user_authentication, tmp_path):
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    source = tmp_path / "authorization-root.txt"
    source.write_text("alpha beta gamma")
    component = ApiModel("phase1-authorization", "railway", "1.0", "test", "", "", 0, 0, "", user)
    document = DocumentModel("Authorization source", "Root access test", "file", "",
                             str(source), "", 0, 1, user)
    client_db.session.add_all([component, document])
    client_db.session.commit()
    root = client.post("/mapping/roots", json={
        **auth, "api-id": component.id, "work-item-type": "document", "work-item-id": document.id,
    })
    assert root.status_code == HTTPStatus.CREATED
    snippet = client.post("/mapping/roots/snippets", json={
        **auth, "api-id": component.id, "root-id": root.json["id"], "section": "alpha", "offset": 0,
    })
    assert snippet.status_code == HTTPStatus.CREATED
    return component, {
        "api-id": component.id, "root-id": root.json["id"], "snippet-id": snippet.json["id"],
        "work-item-type": "document", "work-item-id": document.id, "work-item-version": "latest",
        "order-index": 1, "section": "alpha", "offset": 0,
    }


@pytest.mark.parametrize("endpoint", ["/mapping/roots", "/mapping/roots/snippets"])
@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
@pytest.mark.parametrize("actor", ["anonymous", "reader", "guest"])
def test_public_read_access_does_not_authorize_root_or_snippet_mutation(
    client, client_db, user_authentication, reader_authentication, guest_authentication,
    tmp_path, endpoint, method, actor
):
    component, payload = _context(client, client_db, user_authentication, tmp_path)
    credentials = {
        "anonymous": {}, "reader": _auth(reader_authentication), "guest": _auth(guest_authentication),
    }[actor]
    readable = client.get(endpoint, query_string={
        **credentials, "api-id": component.id, "root-id": payload["root-id"],
    })
    assert readable.status_code == HTTPStatus.OK
    rejected = client.open(endpoint, method=method, json={**payload, **credentials})
    assert rejected.status_code == HTTPStatus.UNAUTHORIZED
    client_db.session.expire_all()
    assert client_db.session.query(TraceabilityRootModel).filter_by(api_id=component.id).count() == 1
    assert client_db.session.query(TraceabilitySnippetModel).filter_by(api_id=component.id).count() == 1
    assert client_db.session.query(TraceabilitySnippetHistoryModel).filter_by(api_id=component.id).count() == 1


@pytest.mark.parametrize("endpoint", ["/mapping/roots", "/mapping/roots/snippets"])
@pytest.mark.parametrize("actor", ["anonymous", "reader", "guest"])
def test_private_component_read_denial_applies_to_roots_and_snippets(
    client, client_db, user_authentication, reader_authentication, guest_authentication,
    tmp_path, endpoint, actor
):
    component, payload = _context(client, client_db, user_authentication, tmp_path)
    component.read_denials = f"[{reader_authentication.json['id']}]"
    client_db.session.commit()
    credentials = {
        "anonymous": {}, "reader": _auth(reader_authentication), "guest": _auth(guest_authentication),
    }[actor]
    query = {"api-id": component.id, "root-id": payload["root-id"]}
    denied = client.get(endpoint, query_string={**query, **credentials})
    assert denied.status_code == HTTPStatus.UNAUTHORIZED
    owner = client.get(endpoint, query_string={**query, **_auth(user_authentication)})
    assert owner.status_code == HTTPStatus.OK


@pytest.mark.parametrize("operation", ["fork", "new-version"])
@pytest.mark.parametrize("actor", ["anonymous", "guest", "private-reader"])
def test_component_copy_requires_a_writer_account_and_source_read_permission(
    client, client_db, user_authentication, reader_authentication, guest_authentication,
    tmp_path, operation, actor
):
    component, _ = _context(client, client_db, user_authentication, tmp_path)
    if actor == "private-reader":
        component.read_denials = f"[{reader_authentication.json['id']}]"
        client_db.session.commit()
    credentials = {
        "anonymous": {"user-id": user_authentication.json["id"], "token": "invalid-token"},
        "guest": _auth(guest_authentication),
        "private-reader": _auth(reader_authentication),
    }[actor]
    if operation == "new-version":
        response = client.post("/apis/new-version", json={
            **credentials, "api-id": component.id, "new-version": "2.0-denied",
        })
        expected = HTTPStatus.FORBIDDEN if actor == "guest" else HTTPStatus.UNAUTHORIZED
    else:
        response = client.post("/apis", json={
            **credentials, "api-id": component.id, "action": "fork", "api": component.api,
            "library": component.library, "library-version": "2.0-denied",
            "category": component.category,
            "implementation-file": "", "implementation-file-from-row": 0,
            "implementation-file-to-row": 0, "tags": "",
        })
        expected = HTTPStatus.UNAUTHORIZED if actor == "anonymous" else HTTPStatus.FORBIDDEN
    assert response.status_code == expected
    assert client_db.session.query(ApiModel).filter_by(
        api=component.api, library=component.library, library_version="2.0-denied",
    ).count() == 0


def test_existing_search_apis_can_supply_work_items_for_root_selection(
    client, client_db, user_authentication, tmp_path
):
    component, _ = _context(client, client_db, user_authentication, tmp_path)
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    term = "phase1-existing-item-search"
    requirement = SwRequirementModel(term + " requirement", "Searchable existing requirement.", user)
    other_requirement = SwRequirementModel("Unrelated requirement", "Not a search match.", user)
    document = DocumentModel(term + " document", "Searchable existing document.", "file", "",
                             str(tmp_path / "authorization-root.txt"), "", 0, 1, user)
    other_document = DocumentModel("Unrelated document", "Not a search match.", "file", "",
                                   str(tmp_path / "authorization-root.txt"), "", 0, 1, user)
    client_db.session.add_all([requirement, other_requirement, document, other_document])
    client_db.session.commit()
    for endpoint, item_type, item in (
        ("/sw-requirements", "sw-requirement", requirement), ("/documents", "document", document),
    ):
        found = client.get(endpoint, query_string={"search": term})
        assert found.status_code == HTTPStatus.OK
        assert [row["id"] for row in found.json] == [item.id]
        selected = client.post("/mapping/roots", json={
            **auth, "api-id": component.id, "work-item-type": item_type, "work-item-id": item.id,
        })
        assert selected.status_code == HTTPStatus.CREATED
        assert selected.json["work_item_id"] == item.id
