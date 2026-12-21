from http import HTTPStatus
from pathlib import Path

import pytest

from db.models.api import ApiModel
from db.models.document import DocumentModel
from db.models.justification import JustificationModel
from db.models.api_justification import ApiJustificationModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.api_sw_requirement import ApiSwRequirementModel, ApiSwRequirementHistoryModel
from db.models.sw_requirement import SwRequirementModel
from db.models.traceability_snippet import TraceabilitySnippetHistoryModel, TraceabilitySnippetModel
from db.models.user import UserModel
from api import get_root_traceability_sections


def _auth(user_authentication):
    return {"user-id": user_authentication.json["id"],
            "token": user_authentication.json["token"]}


def _api_and_document(client_db, user_authentication, tmp_path):
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]).one()
    source = tmp_path / "railway_spec.txt"
    source.write_text("Railway safety requirement section.\nSecond section.\n")
    api = ApiModel("traceability-root-test", "test-library", "1.0", "test-category", "", "", 0, 0, "", user)
    document = DocumentModel("Railway specification", "test source", "file", "",
                             str(source), "", 0, 1, user)
    client_db.session.add_all([api, document])
    client_db.session.commit()
    return api, document


def test_traceability_roots_crud_and_version_listing(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    auth = _auth(user_authentication)
    response = client.post("/mapping/roots", json={
        **auth, "api-id": api.id, "work-item-type": "document",
        "work-item-id": document.id, "work-item-version": "1",
    })
    assert response.status_code == HTTPStatus.CREATED
    root_id = response.json["id"]
    assert response.json["version_mode"] == "pinned"
    assert response.json["work_item"]["url"] == document.url

    response = client.get("/mapping/roots", query_string={**auth, "api-id": api.id})
    assert response.status_code == HTTPStatus.OK
    assert len(response.json) == 1

    response = client.get("/work-items/history", query_string={
        **auth, "api-id": api.id, "work_item_type": "document", "id": document.id,
    })
    assert response.status_code == HTTPStatus.OK
    assert [row["version"] for row in response.json] == [1]

    response = client.put("/mapping/roots", json={
        **auth, "api-id": api.id, "root-id": root_id, "work-item-version": "latest",
        "order-index": 2,
    })
    assert response.status_code == HTTPStatus.OK
    assert response.json["version_mode"] == "latest"
    assert response.json["order_index"] == 2

    response = client.delete("/mapping/roots", json={
        **auth, "api-id": api.id, "root-id": root_id,
    })
    assert response.status_code == HTTPStatus.OK


def test_document_root_specification_and_versioned_snippets(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    auth = _auth(user_authentication)
    created = client.post("/mapping/roots", json={
        **auth, "api-id": api.id, "work-item-type": "document",
        "work-item-id": document.id,
    })
    assert created.status_code == HTTPStatus.CREATED
    root_id = created.json["id"]

    response = client.get("/mapping/roots/specification", query_string={
        **auth, "api-id": api.id, "root-id": root_id,
    })
    assert response.status_code == HTTPStatus.OK
    assert "Railway safety requirement section." in response.json["raw_specification"]

    response = client.post("/mapping/roots/snippets", json={
        **auth, "api-id": api.id, "root-id": root_id,
        "section": "Railway safety requirement section.", "offset": 0,
    })
    assert response.status_code == HTTPStatus.CREATED
    snippet_id = response.json["id"]
    assert response.json["version"] == 1

    response = client.put("/mapping/roots/snippets", json={
        **auth, "api-id": api.id, "snippet-id": snippet_id,
        "section": "Second section.", "offset": 36,
    })
    assert response.status_code == HTTPStatus.OK
    assert response.json["version"] == 2

    history = client_db.session.query(TraceabilitySnippetHistoryModel).filter_by(
        id=snippet_id).order_by(TraceabilitySnippetHistoryModel.version).all()
    assert [row.version for row in history] == [1, 2]

    response = client.get("/mapping/roots/snippets", query_string={
        **auth, "api-id": api.id, "root-id": root_id,
    })
    assert response.status_code == HTTPStatus.OK
    assert len(response.json) == 1

    response = client.delete("/mapping/roots/snippets", json={
        **auth, "api-id": api.id, "snippet-id": snippet_id,
    })
    assert response.status_code == HTTPStatus.OK


def test_mapping_can_be_scoped_to_a_traceability_root(
    client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]).one()
    root = TraceabilityRootModel(
        api_id=api.id, work_item_type="document",
        work_item_id=document.id, work_item_version=None, order_index=0,
    )
    requirement = SwRequirementModel("Railway root mapping", "A root-scoped requirement.", user)
    client_db.session.add_all([root, requirement])
    client_db.session.flush()
    mapping = ApiSwRequirementModel(
        api, requirement, "Railway safety requirement section.", 0, 100, user,
        root_id=root.id,
    )
    client_db.session.add(mapping)
    client_db.session.commit()

    assert mapping.root_id == root.id
    assert mapping.as_dict(db_session=client_db.session)["root_id"] == root.id
    history = client_db.session.query(ApiSwRequirementHistoryModel).filter_by(
        id=mapping.id).one()
    assert history.root_id == root.id


def test_root_and_snippet_delete_guards_preserve_mapped_sections(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]).one()
    root = TraceabilityRootModel(
        api_id=api.id, work_item_type="document",
        work_item_id=document.id, work_item_version=None, order_index=0,
    )
    requirement = SwRequirementModel("Protected mapping", "Mapped to a snippet.", user)
    client_db.session.add_all([root, requirement])
    client_db.session.flush()
    snippet = TraceabilitySnippetModel(
        api.id, root.id, "Railway safety requirement section.", 0, user)
    mapping = ApiSwRequirementModel(
        api, requirement, "Railway safety requirement section.", 0, 100, user,
        root_id=root.id,
    )
    client_db.session.add_all([snippet, mapping])
    client_db.session.commit()

    auth = _auth(user_authentication)
    response = client.delete("/mapping/roots/snippets", json={
        **auth, "api-id": api.id, "snippet-id": snippet.id,
    })
    assert response.status_code == HTTPStatus.CONFLICT

    response = client.delete("/mapping/roots", json={
        **auth, "api-id": api.id, "root-id": root.id,
    })
    assert response.status_code == HTTPStatus.CONFLICT


def test_root_traceability_engine_seeds_snippet_boundaries_and_scopes_mappings(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]).one()
    root = TraceabilityRootModel(
        api_id=api.id, work_item_type="document",
        work_item_id=document.id, work_item_version=None, order_index=0,
    )
    requirement = SwRequirementModel("Root engine requirement", "Mapped to root text.", user)
    client_db.session.add_all([root, requirement])
    client_db.session.flush()
    snippet = TraceabilitySnippetModel(
        api.id, root.id, "Railway safety requirement section.", 0, user)
    mapping = ApiSwRequirementModel(
        api, requirement, "Railway safety requirement section.", 0, 100, user,
        root_id=root.id,
    )
    client_db.session.add_all([snippet, mapping])
    client_db.session.commit()

    result = get_root_traceability_sections(client_db, api)
    root_key = str(root.id)
    assert result["roots"][0]["id"] == root.id
    assert len(result["sections"][root_key]) >= 2
    first_section = result["sections"][root_key][0]
    assert first_section["snippets"]
    assert first_section["sw_requirements"]
    assert first_section["offset"] == 0

    auth = _auth(user_authentication)
    response = client.get("/mapping/root/specifications", query_string={
        **auth, "api-id": api.id,
    })
    assert response.status_code == HTTPStatus.OK
    assert str(root.id) in response.json["sections"]


def test_api_mapping_post_persists_explicit_root_id(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    auth = _auth(user_authentication)
    root_response = client.post("/mapping/roots", json={
        **auth, "api-id": api.id, "work-item-type": "document",
        "work-item-id": document.id,
    })
    assert root_response.status_code == HTTPStatus.CREATED
    root_id = root_response.json["id"]

    response = client.post("/mapping/api/sw-requirements", json={
        **auth,
        "api-id": api.id,
        "root-id": root_id,
        "sw-requirement": {
            "title": "API-created root mapping",
            "description": "This requirement belongs to the selected document root.",
        },
        "section": "Railway safety requirement section.",
        "offset": 0,
        "coverage": 100,
    })
    assert response.status_code == HTTPStatus.CREATED
    mapping = client_db.session.query(ApiSwRequirementModel).filter_by(
        api_id=api.id, root_id=root_id).one()
    assert mapping.root_id == root_id


def test_external_document_changes_mark_existing_snippets_stale(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]).one()
    root = TraceabilityRootModel(
        api_id=api.id, work_item_type="document",
        work_item_id=document.id, work_item_version=None, order_index=0,
    )
    client_db.session.add(root)
    client_db.session.flush()
    snippet = TraceabilitySnippetModel(
        api.id, root.id, "Railway safety requirement section.", 0, user)
    client_db.session.add(snippet)
    client_db.session.commit()

    Path(document.url).write_text("Changed external document text.\n")
    result = get_root_traceability_sections(client_db, api)
    assert result["stale_snippets"][str(root.id)][0]["match"] is False

    response = client.get("/mapping/roots/snippets", query_string={
        **_auth(user_authentication), "api-id": api.id, "root-id": root.id,
    })
    assert response.status_code == HTTPStatus.OK
    assert response.json[0]["match"] is False


def test_duplicate_root_revision_update_returns_conflict(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    payload = {
        **_auth(user_authentication), "api-id": api.id,
        "work-item-type": "document", "work-item-id": document.id,
    }
    latest = client.post("/mapping/roots", json=payload)
    pinned = client.post("/mapping/roots", json={**payload, "work-item-version": "1"})
    assert latest.status_code == pinned.status_code == HTTPStatus.CREATED
    assert client.post("/mapping/roots", json=payload).status_code == HTTPStatus.CONFLICT
    response = client.put("/mapping/roots", json={
        **payload, "root-id": pinned.json["id"], "work-item-version": "latest",
    })
    assert response.status_code == HTTPStatus.CONFLICT
    roots = client.get("/mapping/roots", query_string={
        **_auth(user_authentication), "api-id": api.id,
    })
    assert roots.status_code == HTTPStatus.OK
    assert {row["version_mode"] for row in roots.json} == {"latest", "pinned"}


def test_component_deletion_cascades_roots_snippets_and_snippet_history(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    auth = _auth(user_authentication)
    root = client.post("/mapping/roots", json={
        **auth, "api-id": api.id, "work-item-type": "document", "work-item-id": document.id,
    })
    assert root.status_code == HTTPStatus.CREATED
    snippet = client.post("/mapping/roots/snippets", json={
        **auth, "api-id": api.id, "root-id": root.json["id"],
        "section": "Railway safety requirement section.", "offset": 0,
    })
    assert snippet.status_code == HTTPStatus.CREATED
    component_id = api.id
    response = client.delete("/apis", json={
        **auth, "api-id": component_id, "api": api.api,
        "library": api.library, "library-version": api.library_version,
    })
    assert response.status_code == HTTPStatus.OK
    client_db.session.expire_all()
    assert client_db.session.query(TraceabilityRootModel).filter_by(api_id=component_id).count() == 0
    assert client_db.session.query(TraceabilitySnippetModel).filter_by(api_id=component_id).count() == 0
    assert client_db.session.query(TraceabilitySnippetHistoryModel).filter_by(api_id=component_id).count() == 0


@pytest.mark.parametrize("operation", ["new-version", "fork"])
def test_new_component_version_copies_roots_snippets_and_mapping_root_ids(
    client, client_db, user_authentication, tmp_path, operation
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    root = TraceabilityRootModel(
        api_id=api.id, work_item_type="document", work_item_id=document.id,
        work_item_version=1, order_index=3,
    )
    requirement = SwRequirementModel("Versioned railway root mapping", "Supervise braking.", user)
    client_db.session.add_all([root, requirement])
    client_db.session.flush()
    client_db.session.add(TraceabilitySnippetModel(
        api.id, root.id, "Railway safety requirement section.", 0, user,
    ))
    client_db.session.add(ApiSwRequirementModel(
        api, requirement, "Railway safety requirement section.", 0, 100, user, root_id=root.id,
    ))
    client_db.session.commit()
    original_api_id, original_root_id = api.id, root.id
    if operation == "new-version":
        response = client.post("/apis/new-version", json={
            **auth, "api-id": api.id, "new-version": "fork-" + str(api.id),
        })
    else:
        response = client.post("/apis", json={
            **auth, "api-id": api.id, "action": "fork", "api": api.api,
            "library": api.library, "library-version": "fork-" + str(api.id),
            "category": api.category,
            "implementation-file": "", "implementation-file-from-row": 0,
            "implementation-file-to-row": 0, "tags": "",
        })
    assert response.status_code == HTTPStatus.CREATED
    copied_api_id = response.json["id"]
    assert copied_api_id != original_api_id
    copied_root = client_db.session.query(TraceabilityRootModel).filter_by(api_id=copied_api_id).one()
    assert copied_root.id != original_root_id
    assert copied_root.work_item_id == document.id
    assert copied_root.work_item_version == 1
    assert copied_root.order_index == 3
    copied_snippet = client_db.session.query(TraceabilitySnippetModel).filter_by(
        api_id=copied_api_id, root_id=copied_root.id,
    ).one()
    assert copied_snippet.section == "Railway safety requirement section."
    copied_mapping = client_db.session.query(ApiSwRequirementModel).filter_by(
        api_id=copied_api_id, sw_requirement_id=requirement.id,
    ).one()
    assert copied_mapping.root_id == copied_root.id
    assert client_db.session.query(ApiSwRequirementModel).filter_by(
        api_id=original_api_id, root_id=original_root_id,
    ).count() == 1


def test_multiple_document_and_work_item_roots_have_independent_coverage(
    client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    Path(document.url).write_text("AAAA")
    second_source = tmp_path / "second-railway.txt"
    second_source.write_text("BBBBBBBB")
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]
    ).one()
    second_document = DocumentModel("Second railway document", "Coverage test", "file", "",
                                    str(second_source), "", 0, 1, user)
    justification = JustificationModel("Railway review rationale.", user)
    requirement = SwRequirementModel("Braking supervision root", "Supervise braking.", user)
    client_db.session.add_all([second_document, justification, requirement])
    client_db.session.flush()
    first_root = TraceabilityRootModel(
        api_id=api.id, work_item_type="document", work_item_id=document.id,
        work_item_version=None, order_index=0,
    )
    second_root = TraceabilityRootModel(
        api_id=api.id, work_item_type="document", work_item_id=second_document.id,
        work_item_version=None, order_index=1,
    )
    client_db.session.add_all([first_root, second_root])
    client_db.session.flush()
    client_db.session.add(ApiJustificationModel(
        api, justification, "AAAA", 0, 100, user, root_id=first_root.id,
    ))
    client_db.session.commit()
    result = get_root_traceability_sections(client_db, api)
    assert result["total_coverage"] == pytest.approx(33.33)
    assert result["sections"][str(first_root.id)][0]["covered"] == 100
    assert result["sections"][str(second_root.id)][0]["covered"] == 0

    work_item_root = TraceabilityRootModel(
        api_id=api.id, work_item_type="sw_requirement", work_item_id=requirement.id,
        work_item_version=1, order_index=2,
    )
    client_db.session.add(work_item_root)
    client_db.session.flush()
    client_db.session.add(ApiJustificationModel(
        api, justification, "", 0, 100, user, root_id=work_item_root.id,
    ))
    client_db.session.commit()
    result = get_root_traceability_sections(client_db, api)
    assert result["total_coverage"] == pytest.approx(38.46)
    assert result["sections"][str(work_item_root.id)][0]["covered"] == 100
    assert result["sections"][str(second_root.id)][0]["covered"] == 0


def test_pinned_root_resolves_historical_content_after_work_item_edit(
    client, client_db, user_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    original_title = document.title
    document.title = "Revised railway source"
    client_db.session.commit()
    payload = {
        **_auth(user_authentication), "api-id": api.id,
        "work-item-type": "document", "work-item-id": document.id,
    }
    pinned = client.post("/mapping/roots", json={**payload, "work-item-version": "1"})
    latest = client.post("/mapping/roots", json=payload)
    assert pinned.status_code == latest.status_code == HTTPStatus.CREATED
    assert pinned.json["work_item"]["title"] == original_title
    assert latest.json["work_item"]["title"] == "Revised railway source"


def test_read_permission_does_not_allow_root_mutation(
    client, client_db, user_authentication, reader_authentication, tmp_path
):
    api, document = _api_and_document(client_db, user_authentication, tmp_path)
    reader = _auth(reader_authentication)
    payload = {
        **reader, "api-id": api.id, "work-item-type": "document", "work-item-id": document.id,
    }
    assert client.get("/mapping/roots", query_string={
        **reader, "api-id": api.id,
    }).status_code == HTTPStatus.OK
    assert client.post("/mapping/roots", json=payload).status_code == HTTPStatus.UNAUTHORIZED
    assert client_db.session.query(TraceabilityRootModel).filter_by(api_id=api.id).count() == 0


def test_multiple_roots_keep_identical_snippet_text_and_offsets_independent(
    client_db, user_authentication, tmp_path
):
    api, first_document = _api_and_document(client_db, user_authentication, tmp_path)
    Path(first_document.url).write_text("alpha beta gamma")
    second_source = tmp_path / "independent-root.txt"
    second_source.write_text("alpha beta gamma")
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]
    ).one()
    second_document = DocumentModel("Independent source", "Independent root", "file", "",
                                    str(second_source), "", 0, 1, user)
    client_db.session.add(second_document)
    client_db.session.flush()
    roots = []
    for index, document in enumerate((first_document, second_document)):
        root = TraceabilityRootModel(
            api_id=api.id, work_item_type="document", work_item_id=document.id,
            work_item_version=None, order_index=index,
        )
        client_db.session.add(root)
        client_db.session.flush()
        roots.append(root)
    first_snippet = TraceabilitySnippetModel(api.id, roots[0].id, "alpha", 0, user)
    second_snippet = TraceabilitySnippetModel(api.id, roots[1].id, "beta", 6, user)
    client_db.session.add_all([first_snippet, second_snippet])
    client_db.session.commit()
    result = get_root_traceability_sections(client_db, api)
    first_ids = {
        snippet["id"] for section in result["sections"][str(roots[0].id)]
        for snippet in section["snippets"]
    }
    second_ids = {
        snippet["id"] for section in result["sections"][str(roots[1].id)]
        for snippet in section["snippets"]
    }
    assert first_ids == {first_snippet.id}
    assert second_ids == {second_snippet.id}
    Path(first_document.url).write_text("changed source")
    changed = get_root_traceability_sections(client_db, api)
    assert [item["id"] for item in changed["stale_snippets"][str(roots[0].id)]] == [first_snippet.id]
    assert changed["stale_snippets"][str(roots[1].id)] == []
    assert any(
        snippet["id"] == second_snippet.id
        for section in changed["sections"][str(roots[1].id)] for snippet in section["snippets"]
    )
