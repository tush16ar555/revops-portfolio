-- Tallowmere Systems (fictional). PostgreSQL 14+. Creates and fills schema "revops" objects via load.sql
DROP SCHEMA IF EXISTS revops CASCADE;
CREATE SCHEMA revops;
SET search_path = revops;

CREATE TABLE quarters (
  quarter_id text PRIMARY KEY, start_date date NOT NULL, end_date date NOT NULL,
  status text NOT NULL CHECK (status IN ('closed','live')), company_target_usd numeric(12,2) NOT NULL);
CREATE TABLE teams (
  team_id text PRIMARY KEY, team_name text NOT NULL, segment text NOT NULL UNIQUE, manager_name text NOT NULL);
CREATE TABLE products (
  product_id text PRIMARY KEY, product_name text NOT NULL, cost_pct_of_list numeric(5,4) NOT NULL);
CREATE TABLE applicants (
  applicant_id text PRIMARY KEY, applied_date date NOT NULL, team_id text NOT NULL REFERENCES teams,
  source text NOT NULL, screened_date date, interviewed_date date, offered_date date, accepted_date date,
  start_date date, final_status text NOT NULL);
CREATE TABLE sellers (
  seller_id text PRIMARY KEY, seller_name text NOT NULL, team_id text NOT NULL REFERENCES teams,
  hire_date date NOT NULL, end_date date, base_salary_usd numeric(10,2) NOT NULL,
  target_variable_usd numeric(10,2) NOT NULL, applicant_id text UNIQUE REFERENCES applicants);
CREATE TABLE quotas (
  seller_id text NOT NULL REFERENCES sellers, quarter_id text NOT NULL REFERENCES quarters,
  quota_usd numeric(12,2) NOT NULL, ramp_factor numeric(4,2) NOT NULL, PRIMARY KEY (seller_id, quarter_id));
CREATE TABLE campaigns (
  campaign_id text PRIMARY KEY, campaign_name text NOT NULL, source text NOT NULL,
  quarter_id text NOT NULL REFERENCES quarters, cost_usd numeric(12,2) NOT NULL);
CREATE TABLE accounts (
  account_id text PRIMARY KEY, account_name text NOT NULL, domain text NOT NULL, segment text NOT NULL,
  industry text NOT NULL, employees int NOT NULL, region text NOT NULL, created_date date NOT NULL);
CREATE TABLE contacts (
  contact_id text PRIMARY KEY, account_id text NOT NULL REFERENCES accounts, first_name text NOT NULL,
  last_name text NOT NULL, email text NOT NULL, phone text, job_title text NOT NULL, created_date date NOT NULL);
CREATE TABLE leads (
  lead_id text PRIMARY KEY, created_at timestamp NOT NULL, source text NOT NULL,
  campaign_id text REFERENCES campaigns, segment text NOT NULL, region text NOT NULL,
  seller_id text NOT NULL REFERENCES sellers, first_response_at timestamp, mql_date date, sql_date date,
  status text NOT NULL, account_id text REFERENCES accounts, contact_id text REFERENCES contacts);
CREATE TABLE deals (
  deal_id text PRIMARY KEY, deal_name text NOT NULL, account_id text NOT NULL REFERENCES accounts,
  contact_id text NOT NULL REFERENCES contacts, lead_id text UNIQUE REFERENCES leads,
  seller_id text NOT NULL REFERENCES sellers, segment text NOT NULL, source text NOT NULL,
  product_id text NOT NULL REFERENCES products, created_date date NOT NULL, close_date date NOT NULL,
  stage_id text NOT NULL, status text NOT NULL CHECK (status IN ('open','won','lost')),
  list_price_usd numeric(12,2) NOT NULL, discount_pct numeric(5,4) NOT NULL, amount_usd numeric(12,2) NOT NULL,
  cost_usd numeric(12,2) NOT NULL, gross_margin_pct numeric(6,4) NOT NULL, lost_reason text);
CREATE TABLE deal_stage_history (
  deal_id text NOT NULL REFERENCES deals, stage_seq int NOT NULL, stage_id text NOT NULL,
  entered_date date NOT NULL, exited_date date, PRIMARY KEY (deal_id, stage_seq));
CREATE TABLE pipeline_snapshots (
  snapshot_date date NOT NULL, quarter_id text NOT NULL REFERENCES quarters, week_of_quarter int NOT NULL,
  deal_id text NOT NULL REFERENCES deals, seller_id text NOT NULL REFERENCES sellers, stage_id text NOT NULL,
  forecast_category text NOT NULL, amount_usd numeric(12,2) NOT NULL, expected_close_date date NOT NULL,
  PRIMARY KEY (snapshot_date, deal_id));
CREATE TABLE activities (
  activity_id text PRIMARY KEY, activity_at timestamp NOT NULL, seller_id text NOT NULL REFERENCES sellers,
  activity_type text NOT NULL, lead_id text REFERENCES leads, deal_id text REFERENCES deals,
  CHECK ((lead_id IS NULL) <> (deal_id IS NULL)));
CREATE TABLE renewals (
  renewal_id text PRIMARY KEY, account_id text NOT NULL REFERENCES accounts, deal_id text REFERENCES deals,
  original_source text NOT NULL, due_date date NOT NULL, arr_before_usd numeric(12,2) NOT NULL,
  arr_after_usd numeric(12,2) NOT NULL, outcome text NOT NULL);
