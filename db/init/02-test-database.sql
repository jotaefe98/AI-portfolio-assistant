-- A second database with the same setup, for the integration tests only. They may wipe it,
-- so local development data in `portfolio` is never touched. Local and CI only: the cloud
-- has no test database.
--
-- Runs after 01-roles.sql when the local volume is first created. For an older volume, run
-- it once by hand (see the README).

CREATE DATABASE portfolio_test OWNER portfolio_owner;

\connect portfolio_test

CREATE EXTENSION IF NOT EXISTS vector;
ALTER DEFAULT PRIVILEGES FOR ROLE portfolio_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO portfolio_app;
