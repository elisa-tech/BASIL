"""Transactional 2.0 upgrade and repeat-execution tests on PostgreSQL."""
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from db.models.api import ApiModel
from db.models.api_sw_requirement import ApiSwRequirementModel
from db.models.db_base import Base
from db.models.document import DocumentModel
from db.models.sw_requirement import SwRequirementModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.user import UserModel


@pytest.mark.parametrize("existing_custom_root,missing_source", [(False, False), (True, False), (False, True)])
def test_consolidated_upgrade_backfills_preserves_history_and_is_idempotent(
    client_db, tmp_path, existing_custom_root, missing_source
):
    schema = "upgrade_" + uuid4().hex
    source = tmp_path / "railway-source.txt"
    source.write_text("Emergency braking supervision.")
    migration = Path(__file__).resolve().parents[2] / "db/models/migration/postgres_2_0_0.sql"
    with client_db.engine.connect() as connection:
        try:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
            connection.exec_driver_sql(f'SET search_path TO "{schema}"')
            Base.metadata.create_all(connection)
            session = Session(bind=connection, expire_on_commit=False)
            user = UserModel("upgrade", "upgrade@example.test", "test_password", "USER")
            session.add(user)
            session.flush()
            component = ApiModel("Braking", "railway", "1", "test", "", "", 0, 0, "", user)
            requirement = SwRequirementModel("Brake safely", "Stop within movement authority.", user)
            session.add_all([component, requirement])
            session.flush()
            legacy = ApiSwRequirementModel(component, requirement, "Emergency braking supervision.", 0, 100, user)
            session.add(legacy)
            explicit_id = None
            if existing_custom_root:
                document = DocumentModel("Custom root", "Preserve this root.", "file", "", str(source), "", 0, 1, user)
                session.add(document)
                session.flush()
                root = TraceabilityRootModel(api_id=component.id, work_item_type="document",
                                             work_item_id=document.id, work_item_version=1, order_index=0)
                session.add(root)
                session.flush()
                explicit_id = root.id
                explicit = ApiSwRequirementModel(component, requirement, "Emergency braking supervision.",
                                                 0, 100, user, root_id=root.id)
                session.add(explicit)
            session.flush()
            component_id, legacy_id = component.id, legacy.id
            explicit_mapping_id = explicit.id if existing_custom_root else None
            session.commit()
            connection.commit()
            session.close()

            # Reconstruct the pre-root schema, while optionally retaining an
            # additive custom-root installation. All DDL is isolated in this schema.
            for table in ("sw_requirement", "test_specification", "test_case", "justification", "document"):
                for suffix in ("", "_history"):
                    connection.exec_driver_sql(
                        f'ALTER TABLE "{table}_mapping_root{suffix}" RENAME TO "{table}_mapping_api{suffix}"'
                    )
            for table, column in connection.execute(text(
                "SELECT table_name, column_name FROM information_schema.columns "
                "WHERE table_schema = :schema AND column_name LIKE '%mapping_root_id'"
            ), {"schema": schema}).all():
                legacy_column = column.replace("_mapping_root_id", "_mapping_api_id")
                connection.exec_driver_sql(
                    f'ALTER TABLE "{table}" RENAME COLUMN "{column}" TO "{legacy_column}"'
                )
            for table in ("apis", "apis_history"):
                connection.exec_driver_sql(
                    f'ALTER TABLE "{table}" ADD COLUMN raw_specification_url TEXT NOT NULL DEFAULT \'\'')
                connection.execute(text(f'UPDATE "{table}" SET raw_specification_url = :url'), {
                                   "url": "" if missing_source else str(source)})
            if not existing_custom_root:
                for table in ("sw_requirement", "test_specification", "test_case", "justification", "document"):
                    for suffix in ("", "_history"):
                        connection.exec_driver_sql(f'ALTER TABLE "{table}_mapping_api{suffix}" DROP COLUMN root_id')
                for table in ("traceability_snippets_history", "traceability_snippets", "traceability_roots",
                              "safety_assertion_work_item", "safety_assertions_history", "safety_assertions"):
                    connection.exec_driver_sql(f'DROP TABLE "{table}"')
            connection.commit()

            if missing_source:
                with pytest.raises(Exception, match="have no traceability root"):
                    with connection.connection.cursor() as cursor:
                        cursor.execute(migration.read_text())
                connection.connection.rollback()
                connection.rollback()
                assert connection.execute(text(
                    "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = :schema "
                    "AND table_name IN ('apis', 'apis_history') AND column_name = 'raw_specification_url'"
                ), {"schema": schema}).scalar_one() == 2
                return

            for _ in range(2):
                with connection.connection.cursor() as cursor:
                    cursor.execute(migration.read_text())
                connection.commit()
            roots = connection.execute(text(
                "SELECT id FROM traceability_roots WHERE api_id = :id ORDER BY id"
            ), {"id": component_id}).scalars().all()
            assert len(roots) == (2 if existing_custom_root else 1)
            migrated = next(root for root in roots if root != explicit_id)
            assert connection.execute(text(
                "SELECT root_id FROM sw_requirement_mapping_root WHERE id = :id"
            ), {"id": legacy_id}).scalar_one() == migrated
            assert connection.execute(text(
                "SELECT root_id FROM sw_requirement_mapping_root_history WHERE id = :id"
            ), {"id": legacy_id}).scalars().all() == [migrated]
            if existing_custom_root:
                assert connection.execute(text(
                    "SELECT root_id FROM sw_requirement_mapping_root WHERE id = :id"
                ), {"id": explicit_mapping_id}).scalar_one() == explicit_id
            assert connection.execute(text(
                "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = :schema "
                "AND table_name IN ('apis', 'apis_history') AND column_name = 'raw_specification_url'"
            ), {"schema": schema}).scalar_one() == 0
            assert connection.execute(text(
                "SELECT document_url FROM traceability_migration_source_history WHERE api_id = :id"
            ), {"id": component_id}).scalars().all() == [str(source)]
            assert connection.execute(text(
                "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = :schema "
                "AND column_name LIKE '%mapping_api_id'"
            ), {"schema": schema}).scalar_one() == 0
        finally:
            connection.rollback()
            connection.exec_driver_sql("SET search_path TO public")
            connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            connection.commit()
