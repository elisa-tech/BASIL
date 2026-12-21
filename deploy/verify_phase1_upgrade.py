"""CI rehearsal: seed the old installation, then verify its native-root upgrade."""
import json
from pathlib import Path
import sys

from sqlalchemy import inspect

from db.db_orm import DbInterface
from db.models.api import ApiModel
from db.models.api_sw_requirement import ApiSwRequirementModel
from db.models.sw_requirement import SwRequirementModel
from db.models.user import UserModel

STATE = Path("/tmp/basil-phase1-upgrade-state.json")
SOURCE = Path("/tmp/basil-phase1-upgrade-source.txt")
DATABASE = "phase1_upgrade_rehearsal"


def seed():
    from db.models.init_db import initialization
    initialization(db_name=DATABASE)
    dbi = DbInterface(DATABASE)
    try:
        user = UserModel("upgrade-reviewer", "upgrade@example.test", "test_password", "USER")
        dbi.session.add(user)
        dbi.session.flush()
        SOURCE.write_text("Emergency braking supervision preserves the stopping margin.")
        # This branch is executed with the original 1.8 source on PYTHONPATH.
        component = ApiModel("Railway upgrade", "railway", "1.0", str(SOURCE),
                             "test", "", "", 0, 0, "", user)
        requirement = SwRequirementModel("Stopping margin", "Original reviewed requirement.", user)
        dbi.session.add_all([component, requirement])
        dbi.session.flush()
        mapping = ApiSwRequirementModel(component, requirement, "Emergency braking supervision", 0, 80, user)
        dbi.session.add(mapping)
        dbi.session.commit()
        requirement.description = "Revised requirement awaiting review."
        dbi.session.commit()
        STATE.write_text(json.dumps({
            "component": component.id, "requirement": requirement.id, "mapping": mapping.id,
            "user": user.id, "mapping_version": mapping.current_version(dbi.session),
        }))
        print("Seeded the original BASIL installation and revision history.")
    finally:
        dbi.close()


def verify():
    from api import api as api_module
    from db.models.traceability_root import TraceabilityRootModel
    from db.models.sw_requirement import SwRequirementHistoryModel
    from spdx_manager import SPDXManager, SPDXSnippet

    dbi = DbInterface(DATABASE)
    try:
        state = json.loads(STATE.read_text())
        inspector = inspect(dbi.engine)
        assert "raw_specification_url" not in {column["name"] for column in inspector.get_columns("apis")}
        assert "raw_specification_url" not in {column["name"] for column in inspector.get_columns("apis_history")}
        assert "sw_requirement_mapping_api" not in inspector.get_table_names()
        assert "sw_requirement_mapping_root" in inspector.get_table_names()
        component = dbi.session.get(ApiModel, state["component"])
        mapping = dbi.session.get(ApiSwRequirementModel, state["mapping"])
        roots = dbi.session.query(TraceabilityRootModel).filter_by(api_id=component.id).all()
        assert len(roots) == 1
        assert mapping.root_id == roots[0].id
        assert mapping.section == "Emergency braking supervision" and mapping.offset == 0 and mapping.coverage == 80
        assert mapping.current_version(dbi.session) == state["mapping_version"]
        assert roots[0].resolve_work_item(dbi.session)["url"] == str(SOURCE)
        revisions = dbi.session.query(SwRequirementHistoryModel).filter_by(
            id=state["requirement"]).order_by(SwRequirementHistoryModel.version).all()
        assert [row.description for row in revisions] == [
            "Original reviewed requirement.", "Revised requirement awaiting review.",
        ]
        matrix = api_module.get_root_traceability_sections(dbi, component)
        assert len(matrix["roots"]) == 1
        assert any(section["sw_requirements"] for section in matrix["sections"][str(roots[0].id)])
        user = dbi.session.get(UserModel, state["user"])
        sbom = SPDXManager(user=user, library_name="railway", apis=[component], dbi=dbi)
        snippets = [item for item in sbom.sbom if isinstance(item, SPDXSnippet)]
        assert snippets and all(item.from_file.spdx_id.endswith(f":root:{roots[0].id}") for item in snippets)
        assert "Traceability roots" in component.to_html()
        print("UPGRADE_REHEARSAL_PASSED: old data, versions, roots, coverage, HTML and SPDX verified.")
    finally:
        dbi.close()


if __name__ == "__main__":
    {"seed": seed, "verify": verify}[sys.argv[1]]()
