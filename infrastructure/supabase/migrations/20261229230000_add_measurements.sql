-- The numbers a run measured: eval scores, times and costs.
-- A run's type is now 'unit_tests', 'integration_tests', 'evals' or 'workflow_run'.

create table metrics.measurements (
    run_id text not null references metrics.runs (id),
    kind text not null check (kind in ('client', 'component', 'workflow')),
    name text not null, -- folder name, e.g. 'web_scraper'
    metric text not null, -- as in the README, e.g. 'Correct' or 'cost_usd'
    value double precision not null, -- scores are 0 to 1
    target double precision, -- the README's target at the time; empty if it had none
    primary key (run_id, kind, name, metric)
);

grant select, insert, update on metrics.measurements to metrics_writer;
grant select on metrics.measurements to metrics_reader;
