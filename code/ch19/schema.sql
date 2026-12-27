-- Run once by the owner of the database, never by the application.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    tenant     text        NOT NULL,
    model      text        NOT NULL,
    id         text        NOT NULL,
    acl        text[]      NOT NULL CHECK (cardinality(acl) > 0),  -- groups that may read it
    body       text        NOT NULL,
    body_hash  text        NOT NULL,
    embedding  vector(768) NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant, model, id)
);
CREATE TABLE IF NOT EXISTS sync_runs (  -- how old may our copy of the permissions be?
    tenant      text PRIMARY KEY,
    finished_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS documents_acl ON documents USING gin (acl);

ALTER TABLE documents ENABLE ROW LEVEL SECURITY;

DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'kb_reader') THEN
        CREATE ROLE kb_reader LOGIN;  -- give it a password outside this file
    END IF;
END $$;
GRANT SELECT ON documents TO kb_reader;

-- No setting means no rows: NULL or an empty list never overlaps with an acl.
DROP POLICY IF EXISTS readable ON documents;
CREATE POLICY readable ON documents FOR SELECT TO kb_reader USING (
    tenant = current_setting('app.tenant', true)
    AND acl && string_to_array(current_setting('app.groups', true), ',')
);
