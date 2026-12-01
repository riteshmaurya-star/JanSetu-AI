-- Create least-privilege application user for PostgreSQL
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'jansetu_app') THEN
    CREATE ROLE jansetu_app WITH LOGIN PASSWORD 'app_secure_password';
  END IF;
END
$$;

GRANT CONNECT ON DATABASE jansetu TO jansetu_app;
GRANT USAGE ON SCHEMA public TO jansetu_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO jansetu_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO jansetu_app;
