BEGIN;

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

COMMIT;
