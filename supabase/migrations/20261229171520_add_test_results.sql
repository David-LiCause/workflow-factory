-- How many tests of each client, component and workflow passed and failed in a run.
-- A new table, rather than columns on coverage, so code that writes the old tables keeps working.

create table metrics.test_results (
    run_id text not null references metrics.runs (id),
    kind text not null check (kind in ('client', 'component', 'workflow')),
    name text not null, -- folder name, e.g. 'web_scraper'
    passed bigint not null,
    failed bigint not null, -- includes tests that crashed
    primary key (run_id, kind, name)
);

grant select, insert, update on metrics.test_results to metrics_writer;
grant select on metrics.test_results to metrics_reader;
