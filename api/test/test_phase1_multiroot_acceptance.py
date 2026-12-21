"""Multi-root view, repair and export acceptance."""
from http import HTTPStatus

import pytest

from db.models.api import ApiModel
from db.models.api_sw_requirement import ApiSwRequirementModel
from db.models.api_test_specification import ApiTestSpecificationModel
from db.models.api_test_case import ApiTestCaseModel
from db.models.sw_requirement_sw_requirement import SwRequirementSwRequirementModel
from db.models.test_case import TestCaseModel as CaseModel
from db.models.test_specification import TestSpecificationModel as SpecificationModel
from db.models.test_specification_test_case import TestSpecificationTestCaseModel as SpecificationCaseMapping
from db.models.document import DocumentModel
from db.models.sw_requirement import SwRequirementModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.traceability_snippet import TraceabilitySnippetModel
from db.models.user import UserModel
from spdx_manager import SPDXManager, SPDXSnippet


def _context(client_db, user_authentication, tmp_path):
    auth = {"user-id": user_authentication.json["id"], "token": user_authentication.json["token"]}
    user = client_db.session.get(UserModel, auth["user-id"])
    component = ApiModel("railway-multiple-roots", "railway", "1", "test", "", "", 0, 0, "", user)
    requirement = SwRequirementModel("Maintain stopping margin", "Emergency braking supervision.", user)
    client_db.session.add_all([component, requirement])
    client_db.session.flush()
    roots, mappings, sources = [], [], []
    for index in range(2):
        source = tmp_path / f"root-{index}.txt"
        source.write_text("alpha beta gamma")
        document = DocumentModel(f"Railway source {index}", "Independent source", "file", "",
                                 str(source), "", 0, 1, user)
        client_db.session.add(document)
        client_db.session.flush()
        root = TraceabilityRootModel(api_id=component.id, work_item_type="document",
                                     work_item_id=document.id, work_item_version=1, order_index=index)
        client_db.session.add(root)
        client_db.session.flush()
        mapping = ApiSwRequirementModel(component, requirement, "alpha", 0, 100, user, root_id=root.id)
        client_db.session.add(mapping)
        client_db.session.add(TraceabilitySnippetModel(component.id, root.id, "beta", 6, user))
        roots.append(root)
        mappings.append(mapping)
        sources.append(source)
    client_db.session.commit()
    return auth, user, component, roots, mappings, sources


def test_dynamic_view_scopes_same_work_item_and_identical_text_to_each_root(
    client, client_db, user_authentication, tmp_path
):
    auth, _, component, roots, mappings, _ = _context(client_db, user_authentication, tmp_path)
    response = client.get("/mapping/root/dynamic-view", query_string={**auth, "api-id": component.id})
    assert response.status_code == HTTPStatus.OK
    assert len(response.json["root_views"]) == 2
    for index, view in enumerate(response.json["root_views"]):
        assert view["root"]["id"] == roots[index].id
        assert view["specification"] == "alpha beta gamma"
        snippets = view["sw_requirements"][0]["snippets"]
        assert [item["relation_id"] for item in snippets] == [mappings[index].id]
        assert {item["root_id"] for item in snippets} == {roots[index].id}
        assert any(section["snippets"] for section in view["sections"])
    selected = client.get("/mapping/root/dynamic-view", query_string={
        **auth, "api-id": component.id, "root-id": roots[1].id,
    })
    assert [view["root"]["id"] for view in selected.json["root_views"]] == [roots[1].id]


def test_repair_changes_only_selected_root_and_preserves_other_offsets(
    client, client_db, user_authentication, tmp_path
):
    auth, _, component, roots, mappings, sources = _context(client_db, user_authentication, tmp_path)
    sources[0].write_text("new alpha beta gamma")
    args = {**auth, "id": component.id, "root-id": roots[0].id}
    checked = client.get("/apis/check-specification", query_string=args)
    assert checked.status_code == HTTPStatus.OK
    assert [item["id"] for item in checked.json["sw-requirements"]["warning"]] == [mappings[0].id]
    assert client.get("/apis/fix-specification-warnings", query_string=args).status_code == HTTPStatus.OK
    client_db.session.expire_all()
    assert mappings[0].offset == 4
    assert mappings[1].offset == 0


def test_html_and_spdx_preserve_distinct_root_and_revision_context(
    client_db, user_authentication, tmp_path
):
    _, user, component, roots, _, sources = _context(client_db, user_authentication, tmp_path)
    html = component.to_html()
    assert "Railway source 0" in html and "Railway source 1" in html
    assert "revision 1" in html
    manager = SPDXManager(user=user, library_name="railway", apis=[component], dbi=client_db)
    snippets = [item for item in manager.sbom if isinstance(item, SPDXSnippet)]
    assert {snippet.from_file.spdx_id for snippet in snippets} == {
        f"spdx:file:basil:api:{component.id}:root:{root.id}" for root in roots
    }
    assert {snippet.name for snippet in snippets} == {str(source) for source in sources}


@pytest.mark.parametrize("item_type", [
    "document", "sw-requirement", "test-case", "test-specification", "justification",
])
def test_root_picker_search_is_authenticated_by_component_read_policy(
    client, client_db, user_authentication, tmp_path, item_type
):
    auth, _, component, _, _, _ = _context(client_db, user_authentication, tmp_path)
    response = client.get("/mapping/roots/work-items", query_string={
        **auth, "api-id": component.id, "work-item-type": item_type, "search": "Railway",
    })
    assert response.status_code == HTTPStatus.OK
    assert isinstance(response.json, list)


def test_dynamic_endpoint_preserves_indirect_mappings_in_their_own_root(
    client, client_db, user_authentication, tmp_path
):
    auth, user, component, roots, mappings, _ = _context(client_db, user_authentication, tmp_path)
    child_requirement = SwRequirementModel("Brake sensor integrity", "Monitor input integrity.", user)
    specification = SpecificationModel(
        "Braking verification", "Train configured", "Apply braking", "Stops safely", user)
    case = CaseModel("", "", "Brake intervention", "Check emergency braking.", user)
    client_db.session.add_all([child_requirement, specification, case])
    client_db.session.flush()
    child = SwRequirementSwRequirementModel(mappings[0], None, child_requirement, 100, user)
    direct_ts = ApiTestSpecificationModel(component, specification, "gamma", 11, 100, user, root_id=roots[1].id)
    client_db.session.add_all([child, direct_ts])
    client_db.session.flush()
    client_db.session.add(SpecificationCaseMapping(direct_ts, None, case, 100, user))
    client_db.session.commit()
    response = client.get("/mapping/root/dynamic-view", query_string={**auth, "api-id": component.id})
    assert response.status_code == HTTPStatus.OK
    by_root = {view["root"]["id"]: view for view in response.json["root_views"]}
    first_children = by_root[roots[0].id]["sw_requirements"][0]["snippets"][0]["sw_requirements"]
    assert [item["sw_requirement"]["id"] for item in first_children] == [child_requirement.id]
    assert by_root[roots[1].id]["sw_requirements"][0]["snippets"][0]["sw_requirements"] == []
    cases = by_root[roots[1].id]["test_specifications"][0]["snippets"][0]["test_cases"]
    assert [item["test_case"]["id"] for item in cases] == [case.id]


def test_spdx_keeps_same_url_and_range_distinct_for_different_roots(
    client_db, user_authentication, tmp_path
):
    _, user, component, roots, _, sources = _context(client_db, user_authentication, tmp_path)
    second_document = client_db.session.get(DocumentModel, roots[1].work_item_id)
    second_document.url = str(sources[0])
    roots[1].work_item_version = None
    client_db.session.commit()
    manager = SPDXManager(user=user, library_name="railway", apis=[component], dbi=client_db)
    snippets = [item for item in manager.sbom if isinstance(item, SPDXSnippet)]
    assert len(snippets) == 2
    assert len({item.from_file.spdx_id for item in snippets}) == 2
    assert {item.name for item in snippets} == {str(sources[0])}


def test_work_item_view_filter_does_not_replace_global_component_coverage(
    client, client_db, user_authentication, tmp_path
):
    auth, user, component, roots, _, _ = _context(client_db, user_authentication, tmp_path)
    case = CaseModel("", "", "Brake intervention", "Verify braking.", user)
    client_db.session.add(case)
    client_db.session.flush()
    client_db.session.add(ApiTestCaseModel(component, case, "gamma", 11, 100, user, root_id=roots[0].id))
    client_db.session.commit()
    args = {**auth, "api-id": component.id}
    full = client.get("/mapping/root/specifications", query_string=args)
    filtered = client.get("/mapping/root/specifications", query_string={**args, "mapping-view": "test-cases"})
    assert full.status_code == filtered.status_code == HTTPStatus.OK
    assert filtered.json["total_coverage"] == full.json["total_coverage"]
    sections = [section for group in filtered.json["sections"].values() for section in group]
    assert not any(section["sw_requirements"] for section in sections)
    assert any(section["test_cases"] for section in sections)
    selected = client.get("/mapping/root/dynamic-view", query_string={**args, "root-id": roots[1].id})
    assert selected.json["total_coverage"] == full.json["total_coverage"]


def test_spdx_ranges_use_inclusive_utf8_byte_offsets(client_db, user_authentication, tmp_path):
    _, user, component, roots, mappings, sources = _context(client_db, user_authentication, tmp_path)
    sources[0].write_text("🚆 alpha beta gamma", encoding="utf-8")
    mappings[0].offset = 2
    client_db.session.commit()
    manager = SPDXManager(user=user, library_name="railway", apis=[component], dbi=client_db)
    snippet = next(item for item in manager.sbom if isinstance(item, SPDXSnippet)
                   and item.from_file.spdx_id.endswith(f":root:{roots[0].id}"))
    assert snippet.byte_range.beginIntegerRange == 6
    assert snippet.byte_range.endIntegerRange == 10


def test_actual_mapping_endpoint_allows_same_item_and_range_in_distinct_roots(
    client, client_db, user_authentication, tmp_path
):
    auth, _, component, roots, mappings, _ = _context(client_db, user_authentication, tmp_path)
    additional = client.post("/mapping/roots", json={
        **auth, "api-id": component.id, "work-item-type": "document",
        "work-item-id": roots[0].work_item_id, "work-item-version": "latest",
    })
    assert additional.status_code == HTTPStatus.CREATED
    root_id = additional.json["id"]
    response = client.post("/mapping/api/sw-requirements", json={
        **auth, "api-id": component.id, "root-id": root_id, "section": "alpha", "offset": 0, "coverage": 100,
        "sw-requirement": {"id": mappings[0].sw_requirement_id},
    })
    assert response.status_code == HTTPStatus.CREATED
    assert response.json["root_id"] == root_id and response.json["version"] == "1.1"
    assert client.post("/mapping/api/sw-requirements", json={
        **auth, "api-id": component.id, "root-id": root_id, "section": "alpha", "offset": 0, "coverage": 100,
        "sw-requirement": {"id": mappings[0].sw_requirement_id},
    }).status_code == HTTPStatus.CONFLICT
    client_db.session.expire_all()
    assert client_db.session.query(ApiSwRequirementModel).filter_by(api_id=component.id).count() == 3


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_direct_mapping_cannot_be_changed_through_another_component_or_root(
    client, client_db, user_authentication, tmp_path, method
):
    auth, _, component, roots, mappings, _ = _context(client_db, user_authentication, tmp_path)
    other = _context(client_db, user_authentication, tmp_path)[2]
    base = {**auth, "relation-id": mappings[0].id, "section": "alpha", "offset": 0, "coverage": 0,
            "sw-requirement": {"id": mappings[0].sw_requirement_id}}
    response = client.open("/mapping/api/sw-requirements", method=method, json={**base, "api-id": other.id})
    assert response.status_code in (HTTPStatus.BAD_REQUEST, HTTPStatus.NOT_FOUND, HTTPStatus.PRECONDITION_FAILED)
    wrong_root = client.open("/mapping/api/sw-requirements", method=method, json={
        **base, "api-id": component.id, "root-id": roots[1].id,
    })
    assert wrong_root.status_code == HTTPStatus.CONFLICT
    client_db.session.expire_all()
    assert client_db.session.get(ApiSwRequirementModel, mappings[0].id).coverage == 100
