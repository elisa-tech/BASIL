-- Native traceability roots and persistent document snippets.
-- Apply after the existing BASIL schema is available. Legacy mapping rows remain
-- nullable-root rows until the application migration/backfill assigns root IDs.
BEGIN;

CREATE TABLE IF NOT EXISTS traceability_roots (
    id SERIAL PRIMARY KEY,
    api_id INTEGER NOT NULL REFERENCES apis(id) ON DELETE CASCADE,
    work_item_type VARCHAR(30) NOT NULL,
    work_item_id INTEGER NOT NULL,
    work_item_version INTEGER NULL,
    order_index INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT uq_traceability_root_work_item_revision
        UNIQUE(api_id, work_item_type, work_item_id, work_item_version)
);
CREATE INDEX IF NOT EXISTS ix_traceability_roots_api_id
    ON traceability_roots(api_id);

CREATE TABLE IF NOT EXISTS traceability_snippets (
    id SERIAL PRIMARY KEY,
    api_id INTEGER NOT NULL REFERENCES apis(id) ON DELETE CASCADE,
    root_id INTEGER NOT NULL REFERENCES traceability_roots(id) ON DELETE CASCADE,
    section VARCHAR NOT NULL DEFAULT '',
    "offset" INTEGER NOT NULL DEFAULT 0,
    created_by_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    edited_by_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_traceability_snippets_api_id
    ON traceability_snippets(api_id);
CREATE INDEX IF NOT EXISTS ix_traceability_snippets_root_id
    ON traceability_snippets(root_id);

CREATE TABLE IF NOT EXISTS traceability_snippets_history (
    row_id SERIAL PRIMARY KEY,
    id INTEGER NOT NULL,
    api_id INTEGER NOT NULL,
    root_id INTEGER NOT NULL REFERENCES traceability_roots(id) ON DELETE CASCADE,
    section VARCHAR NOT NULL DEFAULT '',
    "offset" INTEGER NOT NULL DEFAULT 0,
    created_by_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    edited_by_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    version INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_traceability_snippet_revision UNIQUE(id, version)
);
CREATE INDEX IF NOT EXISTS ix_traceability_snippets_history_id
    ON traceability_snippets_history(id);

ALTER TABLE sw_requirement_mapping_api
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;
ALTER TABLE sw_requirement_mapping_api_history
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;

ALTER TABLE test_specification_mapping_api
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;
ALTER TABLE test_specification_mapping_api_history
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;

ALTER TABLE test_case_mapping_api
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;
ALTER TABLE test_case_mapping_api_history
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;

ALTER TABLE justification_mapping_api
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;
ALTER TABLE justification_mapping_api_history
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;

ALTER TABLE document_mapping_api
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;
ALTER TABLE document_mapping_api_history
    ADD COLUMN IF NOT EXISTS root_id INTEGER NULL
    REFERENCES traceability_roots(id) ON DELETE CASCADE;

-- Existing installations may already have root_id without its FK. Repair that
-- case as well as fresh installations; ADD COLUMN IF NOT EXISTS alone is not enough.
DO $$
DECLARE
    mapping_table TEXT;
    root_column SMALLINT;
BEGIN
    FOREACH mapping_table IN ARRAY ARRAY[
        'sw_requirement_mapping_api', 'sw_requirement_mapping_api_history',
        'test_specification_mapping_api', 'test_specification_mapping_api_history',
        'test_case_mapping_api', 'test_case_mapping_api_history',
        'justification_mapping_api', 'justification_mapping_api_history',
        'document_mapping_api', 'document_mapping_api_history',
        'traceability_snippets_history'
    ] LOOP
        SELECT attnum INTO root_column FROM pg_attribute
        WHERE attrelid = to_regclass(mapping_table) AND attname = 'root_id';
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conrelid = to_regclass(mapping_table)
              AND confrelid = 'traceability_roots'::regclass
              AND contype = 'f' AND conkey = ARRAY[root_column]
        ) THEN
            EXECUTE format(
                'ALTER TABLE %I ADD CONSTRAINT %I FOREIGN KEY (root_id) '
                'REFERENCES traceability_roots(id) ON DELETE CASCADE',
                mapping_table, mapping_table || '_root_id_fkey'
            );
        END IF;
    END LOOP;
END $$;

-- Backfill one document root for each legacy API reference document.
-- The document text remains externally hosted; this preserves the existing URL
-- semantics and does not claim to snapshot the external content.
INSERT INTO documents (
    title, description, document_type, spdx_relation, url, section, "offset", valid,
    created_by_id, edited_by_id, status, created_at, updated_at
)
SELECT
    'BASIL legacy root for API ' || a.id,
    'Migrated from the legacy software-component reference document.',
    'file', '', a.raw_specification_url, '', 0, 0,
    a.created_by_id, a.edited_by_id, 'NEW', a.created_at, a.updated_at
FROM apis a
WHERE COALESCE(a.raw_specification_url, '') <> ''
  AND NOT EXISTS (
      SELECT 1 FROM traceability_roots r
      JOIN documents existing_document ON existing_document.id = r.work_item_id
      WHERE r.api_id = a.id AND r.work_item_type = 'document'
        AND existing_document.title = 'BASIL legacy root for API ' || a.id
        AND existing_document.url = a.raw_specification_url
  )
  AND NOT EXISTS (
      SELECT 1 FROM documents d
      WHERE d.title = 'BASIL legacy root for API ' || a.id
        AND d.url = a.raw_specification_url
  );

-- Seed document history because SQL migrations do not invoke SQLAlchemy listeners.
INSERT INTO documents_history (
    id, title, description, document_type, spdx_relation, url, section, "offset", valid,
    created_by_id, edited_by_id, status, version, created_at
)
SELECT d.id, d.title, d.description, d.document_type, d.spdx_relation, d.url,
       d.section, d."offset", d.valid, d.created_by_id, d.edited_by_id, d.status, 1, d.created_at
FROM documents d
WHERE d.title LIKE 'BASIL legacy root for API %'
  AND NOT EXISTS (
      SELECT 1 FROM documents_history h WHERE h.id = d.id
  );

INSERT INTO traceability_roots (api_id, work_item_type, work_item_id, work_item_version, order_index)
SELECT a.id, 'document', d.id, NULL, 0
FROM apis a
JOIN documents d
  ON d.title = 'BASIL legacy root for API ' || a.id
 AND d.url = a.raw_specification_url
WHERE COALESCE(a.raw_specification_url, '') <> ''
  AND NOT EXISTS (
      SELECT 1 FROM traceability_roots r
      JOIN documents existing_document ON existing_document.id = r.work_item_id
      WHERE r.api_id = a.id AND r.work_item_type = 'document'
        AND existing_document.title = 'BASIL legacy root for API ' || a.id
        AND existing_document.url = a.raw_specification_url
  );

UPDATE sw_requirement_mapping_api m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE test_specification_mapping_api m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE test_case_mapping_api m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE justification_mapping_api m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE document_mapping_api m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE sw_requirement_mapping_api_history m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE test_specification_mapping_api_history m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE test_case_mapping_api_history m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE justification_mapping_api_history m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

UPDATE document_mapping_api_history m
SET root_id = r.id
FROM traceability_roots r
JOIN apis a ON a.id = r.api_id
JOIN documents d ON d.id = r.work_item_id
WHERE m.api_id = r.api_id AND m.root_id IS NULL
  AND r.work_item_type = 'document'
  AND d.title = 'BASIL legacy root for API ' || a.id
  AND d.url = a.raw_specification_url;

CREATE INDEX IF NOT EXISTS ix_sw_requirement_mapping_api_root_id
    ON sw_requirement_mapping_api(root_id);
CREATE INDEX IF NOT EXISTS ix_test_specification_mapping_api_root_id
    ON test_specification_mapping_api(root_id);
CREATE INDEX IF NOT EXISTS ix_test_case_mapping_api_root_id
    ON test_case_mapping_api(root_id);
CREATE INDEX IF NOT EXISTS ix_justification_mapping_api_root_id
    ON justification_mapping_api(root_id);
CREATE INDEX IF NOT EXISTS ix_document_mapping_api_root_id
    ON document_mapping_api(root_id);

COMMIT;
