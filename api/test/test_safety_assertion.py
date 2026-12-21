from http import HTTPStatus

import pytest

from db.models.user import UserModel
from db.models.api import ApiModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.sw_requirement import SwRequirementHistoryModel, SwRequirementModel
from db.models.document import DocumentModel
from db.models.api_sw_requirement import ApiSwRequirementModel
from db.models.sw_requirement_sw_requirement import SwRequirementSwRequirementModel
from db.models.safety_assertion import (
    SafetyAssertionHistoryModel,
    SafetyAssertionModel,
    SafetyAssertionWorkItemModel,
)

_URL = "/safety-assertions"


def _auth(user_authentication):
    return {
        "user-id": user_authentication.json["id"],
        "token": user_authentication.json["token"],
    }


def test_create_and_version_safety_assertion(client, client_db, user_authentication):
    payload = {
        **_auth(user_authentication),
        "classification": "ASIL-D",
        "rationale": "The braking monitor shall detect loss of sensor input.",
    }
    response = client.post(_URL, json=payload)
    assert response.status_code == HTTPStatus.CREATED
    assertion_id = response.json["id"]
    assert response.json["version"] == 1

    revised = {
        **_auth(user_authentication),
        "id": assertion_id,
        "classification": "ASIL-D",
        "rationale": "The braking monitor shall detect and report loss of sensor input.",
    }
    response = client.put(_URL, json=revised)
    assert response.status_code == HTTPStatus.OK
    assert response.json["version"] == 2

    history = client_db.session.query(SafetyAssertionHistoryModel).filter(
        SafetyAssertionHistoryModel.assertion_id == assertion_id
    ).order_by(SafetyAssertionHistoryModel.version).all()
    assert [row.version for row in history] == [1, 2]
    assert history[0].rationale != history[1].rationale

    response = client.get(
        f"{_URL}/{assertion_id}/history",
        query_string=_auth(user_authentication),
    )
    assert response.status_code == HTTPStatus.OK
    assert [row["version"] for row in response.json] == [2, 1]
    assert response.json[0]["rationale"] == revised["rationale"]


def test_associate_assertion_with_work_item_and_query_usage(
    client, client_db, user_authentication
):
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]
    ).one()
    assertion = SafetyAssertionModel("QM", "The watchdog remains active.", user)
    work_item = SwRequirementModel("Watchdog requirement", "The watchdog remains active.", user)
    api = ApiModel("safety-usage-api", "test-library", "1.0", "test-category", "", "", 0, 0, "", user)
    client_db.session.add_all([assertion, work_item, api])
    client_db.session.commit()
    root = TraceabilityRootModel(
        api_id=api.id, work_item_type="sw_requirement",
        work_item_id=work_item.id, work_item_version=None, order_index=0,
    )
    client_db.session.add(root)
    client_db.session.commit()

    response = client.post(
        f"{_URL}/{assertion.id}/work-items",
        json={
            **_auth(user_authentication),
            "work_item_type": "sw-requirement",
            "work_item_id": work_item.id,
            "work_item_version": "1",
            "safety_assertion_version": 1,
        },
    )
    assert response.status_code == HTTPStatus.CREATED
    assert response.json["safety_assertion_version"] == 1

    response = client.get(
        f"{_URL}/{assertion.id}/work-items",
        query_string=_auth(user_authentication),
    )
    assert response.status_code == HTTPStatus.OK
    assert len(response.json) == 1
    assert response.json[0]["work_item_id"] == work_item.id

    assert client_db.session.query(SafetyAssertionWorkItemModel).filter_by(
        safety_assertion_id=assertion.id
    ).count() == 1

    response = client.get(
        "/safety-assertions/usage",
        query_string={**_auth(user_authentication), "api-id": api.id},
    )
    assert response.status_code == HTTPStatus.OK
    assert len(response.json) == 1
    assert response.json[0]["assertion_classification"] == "QM"


@pytest.mark.parametrize("classification,rationale", [
    (None, "Statement"), ([], "Statement"), ({}, "Statement"),
    ("QM", None), ("QM", []), ("", "Statement"), ("QM", ""),
    ("X" * 65, "Statement"),
])
def test_assertion_rejects_invalid_fields(
    client, user_authentication, classification, rationale
):
    response = client.post(_URL, json={
        **_auth(user_authentication), "classification": classification, "rationale": rationale,
    })
    assert response.status_code == HTTPStatus.BAD_REQUEST


def test_revision_links_remain_pinned_and_can_be_removed(
    client, client_db, user_authentication
):
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    component = ApiModel("railway-pinned-assertion", "railway", "1.0", "test", "", "", 0, 0, "", user)
    client_db.session.add(component)
    client_db.session.commit()
    created = client.post(_URL, json={
        **auth, "classification": "SIL-4", "rationale": "Braking supervision is safety relevant.",
    })
    assert created.status_code == HTTPStatus.CREATED
    assertion_id = created.json["id"]
    url = f"{_URL}/{assertion_id}/work-items"
    payload = {
        **auth, "work_item_type": "api", "work_item_id": component.id,
        "work_item_version": "1", "safety_assertion_version": 1,
    }
    linked = client.post(url, json=payload)
    assert linked.status_code == HTTPStatus.CREATED
    link_id = linked.json["id"]
    assert client.post(url, json=payload).status_code == HTTPStatus.CONFLICT
    assert client.post(url, json={
        **payload, "work_item_version": "01",
    }).status_code == HTTPStatus.CONFLICT
    assert client.post(url, json={
        **payload, "safety_assertion_version": "invalid",
    }).status_code == HTTPStatus.BAD_REQUEST
    assert client.delete(_URL, json={
        **auth, "id": assertion_id,
    }).status_code == HTTPStatus.CONFLICT
    assert client.put(_URL, json={
        **auth, "id": assertion_id, "classification": "QM",
        "rationale": "Revised determination pending railway review.",
    }).status_code == HTTPStatus.OK

    usage = client.get("/safety-assertions/usage", query_string={
        **auth, "api-id": component.id,
    })
    assert usage.status_code == HTTPStatus.OK
    rows = [row for row in usage.json if row["id"] == link_id]
    assert len(rows) == 1
    assert rows[0]["safety_assertion_version"] == 1
    assert rows[0]["assertion_classification"] == "SIL-4"
    assert rows[0]["assertion_rationale"] == "Braking supervision is safety relevant."

    # Reposting unchanged values must not manufacture another assertion revision.
    unchanged = client.put(_URL, json={
        **auth, "id": assertion_id, "classification": "QM",
        "rationale": "Revised determination pending railway review.",
    })
    assert unchanged.status_code == HTTPStatus.OK
    assert unchanged.json["version"] == 2
    assert client.delete(url, json={
        **auth, "id": link_id,
    }).status_code == HTTPStatus.OK
    assert client.get(url, query_string=auth).json == []
    assert client.get(f"{_URL}/{assertion_id}/history", query_string=auth).status_code == HTTPStatus.OK
    assert client.delete(_URL, json={
        **auth, "id": assertion_id,
    }).status_code == HTTPStatus.OK
    assert client.get(_URL, query_string={
        **auth, "id": assertion_id,
    }).status_code == HTTPStatus.NOT_FOUND


def test_assertion_mutations_require_authentication_and_write_role(
    client, user_authentication, guest_authentication
):
    assert client.post(_URL, json={
        "classification": "QM", "rationale": "Unauthorized",
    }).status_code == HTTPStatus.UNAUTHORIZED
    assert client.post(_URL, json={
        **_auth(guest_authentication), "classification": "QM", "rationale": "Guest",
    }).status_code == HTTPStatus.FORBIDDEN
    created = client.post(_URL, json={
        **_auth(user_authentication), "classification": "QM", "rationale": "Authorized",
    })
    assert created.status_code == HTTPStatus.CREATED
    assertion_id = created.json["id"]
    for method in (client.put, client.delete):
        assert method(_URL, json={
            **_auth(guest_authentication), "id": assertion_id, "rationale": "Changed",
        }).status_code == HTTPStatus.FORBIDDEN
    link_url = f"{_URL}/{assertion_id}/work-items"
    assert client.delete(link_url, json={
        **_auth(guest_authentication), "id": 1,
    }).status_code == HTTPStatus.FORBIDDEN
    assert client.post(link_url, json={
        **_auth(guest_authentication), "work_item_type": "api",
        "work_item_id": 1, "work_item_version": "1",
    }).status_code == HTTPStatus.FORBIDDEN
    for url in (_URL, f"{_URL}/{assertion_id}/history", link_url):
        assert client.get(url).status_code == HTTPStatus.UNAUTHORIZED
    for method in (client.put, client.delete):
        assert method(_URL, json={
            "id": assertion_id, "rationale": "Unauthorized change",
        }).status_code == HTTPStatus.UNAUTHORIZED
    for method in (client.post, client.delete):
        assert method(link_url, json={
            "id": 1, "work_item_type": "api", "work_item_id": 1, "work_item_version": "1",
        }).status_code == HTTPStatus.UNAUTHORIZED
    unchanged = client.get(_URL, query_string={**_auth(user_authentication), "id": assertion_id})
    assert unchanged.json["version"] == 1
    assert unchanged.json["rationale"] == "Authorized"
    assert client.get(link_url, query_string=_auth(user_authentication)).json == []


def test_usage_includes_deeply_nested_work_items_and_excludes_other_components(
    client, client_db, user_authentication
):
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    component = ApiModel("railway-nested-usage", "railway", "1.0", "test", "", "", 0, 0, "", user)
    other = ApiModel("unrelated-usage", "railway", "1.0", "test", "", "", 0, 0, "", user)
    requirements = [
        SwRequirementModel(f"Nested braking requirement {index}", "Railway test.", user)
        for index in range(3)
    ]
    assertion = SafetyAssertionModel("SIL-4", "Braking sensor integrity is maintained.", user)
    client_db.session.add_all([component, other, assertion, *requirements])
    client_db.session.flush()
    direct = ApiSwRequirementModel(component, requirements[0], "", 0, 100, user)
    client_db.session.add(direct)
    client_db.session.flush()
    child = SwRequirementSwRequirementModel(direct, None, requirements[1], 100, user)
    client_db.session.add(child)
    client_db.session.flush()
    grandchild = SwRequirementSwRequirementModel(None, child, requirements[2], 100, user)
    client_db.session.add(grandchild)
    client_db.session.commit()
    linked = client.post(f"{_URL}/{assertion.id}/work-items", json={
        **auth, "work_item_type": "sw-requirement",
        "work_item_id": requirements[2].id, "work_item_version": "1",
    })
    assert linked.status_code == HTTPStatus.CREATED
    visible = client.get("/safety-assertions/usage", query_string={
        **auth, "api-id": component.id,
    })
    assert visible.status_code == HTTPStatus.OK
    assert linked.json["id"] in {row["id"] for row in visible.json}
    unrelated = client.get("/safety-assertions/usage", query_string={
        **auth, "api-id": other.id,
    })
    assert unrelated.status_code == HTTPStatus.OK
    assert unrelated.json == []


def _associate(client, auth, assertion_id, item_type, item_id, item_version, assertion_version=1):
    response = client.post(f"{_URL}/{assertion_id}/work-items", json={
        **auth, "work_item_type": item_type, "work_item_id": item_id,
        "work_item_version": str(item_version), "safety_assertion_version": assertion_version,
    })
    assert response.status_code == HTTPStatus.CREATED
    return response.json


def test_same_assertion_can_be_reused_across_work_item_types(
    client, client_db, user_authentication, tmp_path
):
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    source = tmp_path / "railway-reuse.txt"
    source.write_text("Braking evidence remains applicable.")
    component = ApiModel("assertion-reuse", "railway", "1.0", "test", "", "", 0, 0, "", user)
    requirement = SwRequirementModel("Reusable braking requirement", "Maintain stopping margin.", user)
    document = DocumentModel("Braking evidence", "Railway review record", "file", "",
                             str(source), "", 0, 1, user)
    assertion = SafetyAssertionModel("SIL-4", "The braking evidence supports the requirement.", user)
    client_db.session.add_all([component, requirement, document, assertion])
    client_db.session.flush()
    for index, (item_type, item) in enumerate((("sw_requirement", requirement), ("document", document))):
        client_db.session.add(TraceabilityRootModel(
            api_id=component.id, work_item_type=item_type, work_item_id=item.id,
            work_item_version=1, order_index=index,
        ))
    client_db.session.commit()
    requirement_link = _associate(client, auth, assertion.id, "sw-requirement", requirement.id, 1)
    document_link = _associate(client, auth, assertion.id, "document", document.id, 1)
    links = client.get(f"{_URL}/{assertion.id}/work-items", query_string=auth)
    assert links.status_code == HTTPStatus.OK
    assert {(row["work_item_type"], row["work_item_id"]) for row in links.json} == {
        ("sw-requirement", requirement.id), ("document", document.id),
    }
    usage = client.get("/safety-assertions/usage", query_string={**auth, "api-id": component.id})
    assert usage.status_code == HTTPStatus.OK
    assert {row["id"] for row in usage.json} == {requirement_link["id"], document_link["id"]}
    assert {row["safety_assertion_version"] for row in usage.json} == {1}
    history = client.get(f"{_URL}/{assertion.id}/history", query_string=auth)
    assert [row["version"] for row in history.json] == [1]
    assert client.delete(f"{_URL}/{assertion.id}/work-items", json={
        **auth, "id": requirement_link["id"],
    }).status_code == HTTPStatus.OK
    # Removing one use must not make an assertion with another use deletable.
    assert client.delete(_URL, json={**auth, "id": assertion.id}).status_code == HTTPStatus.CONFLICT
    remaining = client.get(f"{_URL}/{assertion.id}/work-items", query_string=auth)
    assert [row["id"] for row in remaining.json] == [document_link["id"]]


def test_assertion_and_work_item_revisions_keep_independent_immutable_associations(
    client, client_db, user_authentication
):
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    component = ApiModel("assertion-revision-matrix", "railway", "1.0", "test", "", "", 0, 0, "", user)
    requirement = SwRequirementModel("Versioned braking requirement", "Original stopping margin.", user)
    assertion = SafetyAssertionModel("SIL-4", "Original braking determination.", user)
    client_db.session.add_all([component, requirement, assertion])
    client_db.session.flush()
    client_db.session.add(TraceabilityRootModel(
        api_id=component.id, work_item_type="sw_requirement",
        work_item_id=requirement.id, work_item_version=None, order_index=0,
    ))
    client_db.session.commit()
    original = _associate(client, auth, assertion.id, "sw-requirement", requirement.id, 1)
    requirement.description = "Revised stopping margin."
    client_db.session.commit()
    links = client.get(f"{_URL}/{assertion.id}/work-items", query_string=auth)
    assert len(links.json) == 1
    assert links.json[0]["id"] == original["id"]
    assert links.json[0]["work_item_version"] == "1"
    revised = client.put(_URL, json={
        **auth, "id": assertion.id, "classification": "SIL-3",
        "rationale": "Revised braking determination.",
    })
    assert revised.status_code == HTTPStatus.OK
    assert revised.json["version"] == 2
    second = _associate(client, auth, assertion.id, "sw-requirement", requirement.id, 2, 2)
    links = client.get(f"{_URL}/{assertion.id}/work-items", query_string=auth)
    assert {(row["safety_assertion_version"], row["work_item_version"]) for row in links.json} == {
        (1, "1"), (2, "2"),
    }
    usage = client.get("/safety-assertions/usage", query_string={**auth, "api-id": component.id})
    assert usage.status_code == HTTPStatus.OK
    by_id = {row["id"]: row for row in usage.json}
    assert by_id[original["id"]]["assertion_classification"] == "SIL-4"
    assert by_id[original["id"]]["assertion_rationale"] == "Original braking determination."
    assert by_id[second["id"]]["assertion_classification"] == "SIL-3"
    assert by_id[second["id"]]["assertion_rationale"] == "Revised braking determination."
    snapshots = client_db.session.query(SwRequirementHistoryModel).filter_by(
        id=requirement.id
    ).order_by(SwRequirementHistoryModel.version).all()
    assert [(row.version, row.description) for row in snapshots] == [
        (1, "Original stopping margin."), (2, "Revised stopping margin."),
    ]


@pytest.mark.parametrize("operation", ["new-version", "fork"])
def test_component_copy_preserves_work_item_assertions_without_reasserting_component(
    client, client_db, user_authentication, tmp_path, operation
):
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    source = tmp_path / "copy-assertions.txt"
    source.write_text("Braking supervision requirement.")
    component = ApiModel("assertion-copy-" + operation, "railway", "1.0", "test", "", "", 0, 0, "", user)
    requirement = SwRequirementModel("Copied braking requirement", "Maintain braking supervision.", user)
    assertion = SafetyAssertionModel("SIL-4", "The original revision was reviewed.", user)
    client_db.session.add_all([component, requirement, assertion])
    client_db.session.flush()
    root = TraceabilityRootModel(
        api_id=component.id, work_item_type="sw_requirement", work_item_id=requirement.id,
        work_item_version=1, order_index=0,
    )
    client_db.session.add(root)
    client_db.session.flush()
    client_db.session.add(ApiSwRequirementModel(
        component, requirement, "Braking supervision requirement.", 0, 100, user, root_id=root.id,
    ))
    client_db.session.commit()
    work_item_link = _associate(client, auth, assertion.id, "sw-requirement", requirement.id, 1)
    component_link = _associate(client, auth, assertion.id, "api", component.id, 1)
    if operation == "new-version":
        copied = client.post("/apis/new-version", json={
            **auth, "api-id": component.id, "new-version": "2.0",
        })
    else:
        copied = client.post("/apis", json={
            **auth, "api-id": component.id, "action": "fork", "api": component.api,
            "library": component.library, "library-version": "2.0",
            "category": component.category,
            "implementation-file": "", "implementation-file-from-row": 0,
            "implementation-file-to-row": 0, "tags": "",
        })
    assert copied.status_code == HTTPStatus.CREATED
    copied_id = copied.json["id"]
    copied_usage = client.get("/safety-assertions/usage", query_string={**auth, "api-id": copied_id})
    assert copied_usage.status_code == HTTPStatus.OK
    assert [row["id"] for row in copied_usage.json] == [work_item_link["id"]]
    assert copied_usage.json[0]["work_item_version"] == "1"
    assert copied_usage.json[0]["safety_assertion_version"] == 1
    original_usage = client.get("/safety-assertions/usage", query_string={
        **auth, "api-id": component.id,
    })
    assert {row["id"] for row in original_usage.json} == {work_item_link["id"], component_link["id"]}
    associations = client.get(f"{_URL}/{assertion.id}/work-items", query_string=auth)
    assert len(associations.json) == 2
    assert not any(row["work_item_type"] == "api" and row["work_item_id"] == copied_id
                   for row in associations.json)
    history = client.get(f"{_URL}/{assertion.id}/history", query_string=auth)
    assert [row["version"] for row in history.json] == [1]
