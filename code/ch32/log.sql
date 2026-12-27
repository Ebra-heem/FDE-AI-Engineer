CREATE TABLE answers (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asked_at   timestamptz NOT NULL DEFAULT now(),
    topic      text NOT NULL,
    level      text NOT NULL CHECK (level IN ('direct', 'inferred', 'absent', 'down')),
    notes      jsonb NOT NULL DEFAULT '[]'
);
