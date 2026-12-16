-- The app's first tables. Runs once at start (the kit's nexpatch_app.db);
-- never change it after a release: add 0002_<what>.sql.
CREATE TABLE notes (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    body text NOT NULL CHECK (length(body) BETWEEN 1 AND 500),
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
