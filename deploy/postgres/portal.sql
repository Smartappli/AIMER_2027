\set ON_ERROR_STOP on
\getenv app_password PORTAL_DB_PASSWORD
\getenv admin_password PGPASSWORD
BEGIN;
SELECT pg_advisory_xact_lock(20271211);
SELECT :'app_password' <> '' AND :'app_password' <> :'admin_password' AS distinct_password \gset
\if :distinct_password
\else
  DO $$ BEGIN RAISE EXCEPTION 'Choose a distinct portal database password'; END $$;
\endif
SELECT 'CREATE ROLE aimer_portal' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'aimer_portal') \gexec
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_auth_members WHERE member = 'aimer_portal'::regrole) THEN
        RAISE EXCEPTION 'The dedicated portal role already has role memberships';
    END IF;
END $$;
ALTER ROLE aimer_portal LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'app_password';
-- Tenant creation from the portal creates a schema and runs its initial migrations.
GRANT CONNECT, CREATE ON DATABASE :"DBNAME" TO aimer_portal;
ALTER DEFAULT PRIVILEGES GRANT USAGE ON SCHEMAS TO aimer_portal;
ALTER DEFAULT PRIVILEGES GRANT SELECT, INSERT, UPDATE, DELETE, REFERENCES ON TABLES TO aimer_portal;
ALTER DEFAULT PRIVILEGES GRANT USAGE, SELECT ON SEQUENCES TO aimer_portal;
GRANT USAGE ON SCHEMA public TO aimer_portal;
GRANT SELECT, INSERT, UPDATE, DELETE, REFERENCES ON ALL TABLES IN SCHEMA public TO aimer_portal;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO aimer_portal;
DO $$
DECLARE app_schema text;
BEGIN
    IF to_regclass('public.website_client') IS NOT NULL THEN
        FOR app_schema IN SELECT schema_name FROM public.website_client c JOIN pg_namespace n ON n.nspname = c.schema_name
                          WHERE c.schema_name <> 'public' AND n.nspname !~ '^pg_' AND n.nspname <> 'information_schema' LOOP
            EXECUTE format('GRANT USAGE ON SCHEMA %I TO aimer_portal', app_schema);
            EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE, REFERENCES ON ALL TABLES IN SCHEMA %I TO aimer_portal', app_schema);
            EXECUTE format('GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA %I TO aimer_portal', app_schema);
        END LOOP;
    END IF;
END $$;
COMMIT;
