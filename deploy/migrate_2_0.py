"""Apply the transactional native-root upgrade with the matching 2.0 code."""
import argparse
import os
from pathlib import Path
import sys

import psycopg2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db.models.api import ApiModel  # noqa E402
from db.models.api_sw_requirement import ApiSwRequirementModel  # noqa E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="Existing PostgreSQL database to upgrade")
    args = parser.parse_args()
    if "raw_specification_url" in ApiModel.__table__.columns:
        raise RuntimeError("Use the native-root application code before removing legacy columns")
    if ApiSwRequirementModel.__tablename__ != "sw_requirement_mapping_root":
        raise RuntimeError("The mapping models have not been converted to the 2.0 schema")
    connection = psycopg2.connect(
        dbname=args.database, user="basil-admin",
        password=os.environ.get("BASIL_DB_PASSWORD", ""),
        host=os.environ.get("BASIL_DB_HOST", "localhost"),
        port=os.environ.get("BASIL_DB_PORT", "5432"),
    )
    try:
        migration = Path(__file__).resolve().parents[1] / "db/models/migration/postgres_2_0_0.sql"
        with connection.cursor() as cursor:
            cursor.execute(migration.read_text())
        connection.commit()
        print("Native-root migration completed.")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
