-- BASIL 2.0 native-root upgrade. Stop old API workers and back up the database.
-- Use only with the native-root application revision; it no longer reads or
-- writes the retired component source columns. A failed statement rolls back
-- the entire upgrade, including backfill, renames and column removal.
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



-- Keep original API revision source values as migration provenance. The native
-- application does not use this archive as a compatibility fallback.
CREATE TABLE IF NOT EXISTS traceability_migration_source_history (
    history_row_id INTEGER PRIMARY KEY,
    api_id INTEGER NOT NULL,
    api_revision INTEGER NOT NULL,
    document_url TEXT,
    created_by_id INTEGER,
    edited_by_id INTEGER,
    created_at TIMESTAMP
);

DO $upgrade$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = current_schema() AND table_name = 'apis'
          AND column_name = 'raw_specification_url'
    ) THEN
        EXECUTE $archive$
            INSERT INTO traceability_migration_source_history
                (history_row_id, api_id, api_revision, document_url, created_by_id, edited_by_id, created_at)
            SELECT row_id, id, version, raw_specification_url, created_by_id, edited_by_id, created_at
            FROM apis_history
            ON CONFLICT (history_row_id) DO NOTHING
        $archive$;
        EXECUTE $backfill$
-- Native traceability roots and persistent document snippets.
-- Apply after the existing BASIL schema is available. Legacy mapping rows remain
-- nullable-root rows until the application migration/backfill assigns root IDs.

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


        $backfill$;
        IF EXISTS (
            SELECT 1 FROM apis a
            WHERE COALESCE(a.raw_specification_url, '') <> ''
              AND NOT EXISTS (SELECT 1 FROM traceability_roots r WHERE r.api_id = a.id)
        ) THEN
            RAISE EXCEPTION 'Reference-document backfill incomplete; legacy columns retained by rollback';
        END IF;
    END IF;
END $upgrade$;


-- Versioned safety assertions and immutable work-item associations.
CREATE TABLE IF NOT EXISTS safety_assertions (
 id SERIAL PRIMARY KEY, classification VARCHAR(64) NOT NULL, rationale TEXT NOT NULL,
 created_by_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
 edited_by_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS safety_assertions_history (
 row_id SERIAL PRIMARY KEY, assertion_id INTEGER NOT NULL,
 classification VARCHAR(64) NOT NULL, rationale TEXT NOT NULL, version INTEGER NOT NULL,
 created_by_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT uq_safety_assertion_version UNIQUE(assertion_id, version)
);
CREATE INDEX IF NOT EXISTS ix_safety_assertions_history_assertion_id ON safety_assertions_history(assertion_id);
CREATE TABLE IF NOT EXISTS safety_assertion_work_item (
 id SERIAL PRIMARY KEY,
 safety_assertion_id INTEGER NOT NULL REFERENCES safety_assertions(id) ON DELETE RESTRICT,
 safety_assertion_version INTEGER NOT NULL, work_item_type VARCHAR(64) NOT NULL,
 work_item_id INTEGER NOT NULL, work_item_version VARCHAR(64) NOT NULL,
 created_by_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT uq_safety_assertion_work_item_revision UNIQUE
 (safety_assertion_id, safety_assertion_version, work_item_type, work_item_id, work_item_version)
);
CREATE INDEX IF NOT EXISTS ix_safety_assertion_work_item_assertion ON safety_assertion_work_item(safety_assertion_id);
CREATE INDEX IF NOT EXISTS ix_safety_assertion_work_item_target ON safety_assertion_work_item(work_item_type, work_item_id);



DO $rename$
DECLARE
    old_name TEXT;
    new_name TEXT;
    item RECORD;
    unrooted BOOLEAN;
BEGIN
    FOREACH old_name IN ARRAY ARRAY[
        'sw_requirement_mapping_api', 'sw_requirement_mapping_api_history',
        'test_specification_mapping_api', 'test_specification_mapping_api_history',
        'test_case_mapping_api', 'test_case_mapping_api_history',
        'justification_mapping_api', 'justification_mapping_api_history',
        'document_mapping_api', 'document_mapping_api_history'
    ] LOOP
        new_name := replace(old_name, '_mapping_api', '_mapping_root');
        IF to_regclass(old_name) IS NOT NULL THEN
            IF to_regclass(new_name) IS NOT NULL THEN
                RAISE EXCEPTION 'Both % and % exist; resolve duplicate schemas before upgrading', old_name, new_name;
            END IF;
            EXECUTE format('ALTER TABLE %I RENAME TO %I', old_name, new_name);
        END IF;
    END LOOP;

    FOR item IN
        SELECT table_name, column_name FROM information_schema.columns
        WHERE table_schema = current_schema() AND column_name LIKE '%\_mapping\_api\_id' ESCAPE '\'
    LOOP
        EXECUTE format('ALTER TABLE %I RENAME COLUMN %I TO %I', item.table_name, item.column_name,
                       replace(item.column_name, '_mapping_api_id', '_mapping_root_id'));
    END LOOP;

    FOR item IN
        SELECT c.conname, t.relname FROM pg_constraint c
        JOIN pg_class t ON t.oid = c.conrelid JOIN pg_namespace n ON n.oid = t.relnamespace
        WHERE n.nspname = current_schema() AND c.conname LIKE '%mapping_api%'
    LOOP
        EXECUTE format('ALTER TABLE %I RENAME CONSTRAINT %I TO %I', item.relname, item.conname,
                       replace(item.conname, '_mapping_api', '_mapping_root'));
    END LOOP;

    FOR item IN
        SELECT t.relname FROM pg_class t JOIN pg_namespace n ON n.oid = t.relnamespace
        WHERE n.nspname = current_schema() AND t.relkind = 'i' AND t.relname LIKE '%mapping_api%'
    LOOP
        EXECUTE format('ALTER INDEX %I RENAME TO %I', item.relname,
                       replace(item.relname, '_mapping_api', '_mapping_root'));
    END LOOP;

    FOREACH new_name IN ARRAY ARRAY[
        'sw_requirement_mapping_root', 'test_specification_mapping_root',
        'test_case_mapping_root', 'justification_mapping_root', 'document_mapping_root'
    ] LOOP
        EXECUTE format('SELECT EXISTS (SELECT 1 FROM %I WHERE root_id IS NULL)', new_name) INTO unrooted;
        IF unrooted THEN
            RAISE EXCEPTION 'Mappings in % have no traceability root; assign a source before upgrading', new_name;
        END IF;
    END LOOP;

    -- Mapping discriminator values in comments and test-run records must follow
    -- the table renames just as their integer foreign keys do.
    FOR item IN
        SELECT table_name, column_name FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name IN ('comments', 'test_runs')
          AND column_name IN ('parent_table', 'mapping_to', 'relation_to', 'mapping_table')
          AND data_type IN ('text', 'character varying')
    LOOP
        EXECUTE format('UPDATE %I SET %I = replace(%I, %L, %L) WHERE %I LIKE %L',
                       item.table_name, item.column_name, item.column_name,
                       '_mapping_api', '_mapping_root', item.column_name, '%mapping_api%');
    END LOOP;
END $rename$;

-- The preceding native application changes remove every runtime dependency.
-- Preserve columns until this final transactional stage.
ALTER TABLE apis DROP COLUMN IF EXISTS raw_specification_url;
ALTER TABLE apis_history DROP COLUMN IF EXISTS raw_specification_url;

COMMIT;
