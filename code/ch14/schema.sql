CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS passages (
    model      text        NOT NULL,
    id         text        NOT NULL,
    department text        NOT NULL,  -- ALL means every department
    body       text        NOT NULL,
    body_hash  text        NOT NULL,
    embedding  vector(768) NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (model, id)
);
