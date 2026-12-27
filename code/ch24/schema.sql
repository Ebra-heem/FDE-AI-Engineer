CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS builds (
    id          bigserial PRIMARY KEY,
    status      text        NOT NULL DEFAULT 'building',  -- live, old, rejected
    started_at  timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    report      jsonb
);
CREATE UNIQUE INDEX IF NOT EXISTS one_live_build ON builds (status)
    WHERE status = 'live';

CREATE TABLE IF NOT EXISTS chunks (
    build_id  bigint      NOT NULL REFERENCES builds ON DELETE CASCADE,
    source    text        NOT NULL,
    doc_id    text        NOT NULL,
    part      int         NOT NULL,
    acl       text[]      NOT NULL CHECK (cardinality(acl) > 0),
    body      text        NOT NULL,
    embedding vector(768) NOT NULL,
    PRIMARY KEY (build_id, source, doc_id, part)
);

CREATE TABLE IF NOT EXISTS vectors (  -- a cache: deleting it only costs time
    model     text        NOT NULL,
    body_hash text        NOT NULL,
    embedding vector(768) NOT NULL,
    used_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (model, body_hash)
);

CREATE OR REPLACE VIEW live_chunks AS
    SELECT c.*, b.finished_at AS built_at
    FROM chunks c JOIN builds b ON b.id = c.build_id
    WHERE b.status = 'live';
