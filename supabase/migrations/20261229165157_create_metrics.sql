-- Metrics store: one row per test, eval or workflow run, and the test coverage each run measured.
-- Column types match what clients/database creates from the Pydantic models.

create schema metrics;

create table metrics.runs (
    id text primary key,
    type text not null, -- 'unit_tests' for now
    target text not null, -- what ran, e.g. 'all'
    branch text not null,
    commit_sha text not null,
    status text not null check (status in ('running', 'passed', 'failed')),
    started_at timestamptz not null,
    duration_seconds double precision, -- empty while running
    cost_usd double precision, -- empty for runs that cost nothing to make
    actions_url text -- empty for runs outside GitHub Actions
);

create table metrics.coverage (
    run_id text not null references metrics.runs (id),
    kind text not null check (kind in ('client', 'component', 'workflow')),
    name text not null, -- folder name, e.g. 'web_scraper'
    lines_covered bigint not null,
    lines_total bigint not null,
    percent double precision not null,
    primary key (run_id, kind, name)
);

-- Logins. They have no password here, so they can't sign in until one is set by hand.
-- Never put a password in a migration: this repo is public.

-- For GitHub Actions: can add and update metrics, but not delete them or touch anything else.
create role metrics_writer with login;
grant usage on schema metrics to metrics_writer;
grant select, insert, update on all tables in schema metrics to metrics_writer;
alter default privileges in schema metrics grant select, insert, update on tables to metrics_writer;
alter role metrics_writer set search_path = metrics;

-- For the web app: can only read metrics.
create role metrics_reader with login;
grant usage on schema metrics to metrics_reader;
grant select on all tables in schema metrics to metrics_reader;
alter default privileges in schema metrics grant select on tables to metrics_reader;
alter role metrics_reader set search_path = metrics;
alter role metrics_reader set default_transaction_read_only = on;
