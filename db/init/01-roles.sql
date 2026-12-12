-- Runs once, when the local database volume is first created
-- (files in /docker-entrypoint-initdb.d run as the Postgres superuser).
-- In the cloud, the infrastructure code creates these roles instead.
--
-- Two roles, so Row-Level Security is real:
--   portfolio_owner  owns the tables; runs migrations and the admin CLI. Not subject to RLS.
--   portfolio_app    used by the API. Reads and writes rows, but RLS always applies.

CREATE ROLE portfolio_owner LOGIN PASSWORD 'owner-local';
CREATE ROLE portfolio_app LOGIN PASSWORD 'app-local' NOBYPASSRLS;

CREATE DATABASE portfolio OWNER portfolio_owner;

\connect portfolio

-- Installing pgvector needs a superuser, and this script runs as one.
CREATE EXTENSION IF NOT EXISTS vector;

-- Every table portfolio_owner creates from now on is usable by portfolio_app.
-- This keeps role names out of the migrations.
ALTER DEFAULT PRIVILEGES FOR ROLE portfolio_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO portfolio_app;
