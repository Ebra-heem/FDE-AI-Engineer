CREATE TABLE IF NOT EXISTS conversations (
    id          text PRIMARY KEY,
    customer_id text NOT NULL,
    last_used   timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS messages (
    conversation_id text NOT NULL REFERENCES conversations (id) ON DELETE CASCADE,
    seq             integer NOT NULL,
    body            jsonb NOT NULL,
    PRIMARY KEY (conversation_id, seq)
);
