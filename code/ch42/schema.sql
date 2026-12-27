-- Run once by the owner of the database, not by the app.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS files (
    file      text PRIMARY KEY,
    readers   text NOT NULL,              -- all, teachers or staff: the folder it is in
    sha       text NOT NULL,
    seen_at   timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS pieces (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file      text NOT NULL REFERENCES files ON DELETE CASCADE,
    readers   text NOT NULL,
    body      text NOT NULL,
    words     tsvector NOT NULL,
    vector    vector(768) NOT NULL
);
CREATE INDEX IF NOT EXISTS pieces_words ON pieces USING gin (words);
CREATE INDEX IF NOT EXISTS pieces_file ON pieces (file);

ALTER TABLE pieces ENABLE ROW LEVEL SECURITY;
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'campus_app') THEN
        CREATE ROLE campus_app LOGIN;     -- the password is set outside this file
    END IF;
END $$;
GRANT SELECT ON pieces TO campus_app;
DROP POLICY IF EXISTS readable ON pieces;
-- No setting means no rows. A forgotten filter in the code cannot leak anything
CREATE POLICY readable ON pieces FOR SELECT TO campus_app
    USING (readers = ANY (string_to_array(current_setting('app.groups', true), ',')));
