-- The job queue (app/jobs/queue.py). Runs once at start (the kit's
-- nexpatch_app.db); never change it after a release: add 0002_<what>.sql.
CREATE TABLE jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    kind text NOT NULL,
    state text NOT NULL DEFAULT 'queued'
        CHECK (state IN ('queued', 'running', 'needs_review', 'done', 'failed')),
    input jsonb NOT NULL DEFAULT '{}',
    -- [{"name", "state", "started", "finished"}], one per step of the kind
    steps jsonb NOT NULL DEFAULT '[]',
    log text NOT NULL DEFAULT '',
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    started_at timestamptz,
    finished_at timestamptz,
    -- The worker running it touches this every few seconds; a running job
    -- without a touch for 2 minutes was cut off (the app restarted).
    beat_at timestamptz,
    error text
);
-- The worker's claim reads only queued jobs, oldest first.
CREATE INDEX jobs_queued ON jobs (created_at) WHERE state = 'queued';
