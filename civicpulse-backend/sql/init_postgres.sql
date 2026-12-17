-- CivicPulse AI — Dedicated PostgreSQL Database Setup Script
-- Run as a PostgreSQL superuser (e.g. psql -U postgres -f sql/init_postgres.sql)
-- Remember to replace 'change_this_password' with a strong local password and update .env.

CREATE USER civicpulse_user WITH PASSWORD 'change_this_password';
CREATE DATABASE civicpulse_db OWNER civicpulse_user;

\connect civicpulse_db;

GRANT ALL PRIVILEGES ON DATABASE civicpulse_db TO civicpulse_user;
GRANT ALL ON SCHEMA public TO civicpulse_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO civicpulse_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO civicpulse_user;
