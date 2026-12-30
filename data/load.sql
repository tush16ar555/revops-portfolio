-- Run from this folder: psql -d <db> -f load.sql
\set ON_ERROR_STOP on
\i schema.sql
\copy revops.quarters FROM 'quarters.csv' WITH (FORMAT csv, HEADER true)
\copy revops.teams FROM 'teams.csv' WITH (FORMAT csv, HEADER true)
\copy revops.products FROM 'products.csv' WITH (FORMAT csv, HEADER true)
\copy revops.applicants FROM 'applicants.csv' WITH (FORMAT csv, HEADER true)
\copy revops.sellers FROM 'sellers.csv' WITH (FORMAT csv, HEADER true)
\copy revops.quotas FROM 'quotas.csv' WITH (FORMAT csv, HEADER true)
\copy revops.campaigns FROM 'campaigns.csv' WITH (FORMAT csv, HEADER true)
\copy revops.accounts FROM 'accounts.csv' WITH (FORMAT csv, HEADER true)
\copy revops.contacts FROM 'contacts.csv' WITH (FORMAT csv, HEADER true)
\copy revops.leads FROM 'leads.csv' WITH (FORMAT csv, HEADER true)
\copy revops.deals FROM 'deals.csv' WITH (FORMAT csv, HEADER true)
\copy revops.deal_stage_history FROM 'deal_stage_history.csv' WITH (FORMAT csv, HEADER true)
\copy revops.pipeline_snapshots FROM 'pipeline_snapshots.csv' WITH (FORMAT csv, HEADER true)
\copy revops.activities FROM 'activities.csv' WITH (FORMAT csv, HEADER true)
\copy revops.renewals FROM 'renewals.csv' WITH (FORMAT csv, HEADER true)
CREATE INDEX ON revops.deals (close_date); CREATE INDEX ON revops.deals (seller_id); CREATE INDEX ON revops.activities (deal_id, activity_at); CREATE INDEX ON revops.pipeline_snapshots (deal_id); CREATE INDEX ON revops.leads (created_at);
ANALYZE;
