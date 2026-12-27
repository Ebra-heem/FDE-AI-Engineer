CREATE TABLE done_actions (
    key        text PRIMARY KEY,       -- made by the caller before the first try
    request    jsonb NOT NULL,
    result     jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);
