\set ON_ERROR_STOP on
\getenv app_password KNOWLEDGE_APP_PASSWORD
\getenv admin_password PGPASSWORD
BEGIN;
SELECT pg_advisory_xact_lock(20271211);
SELECT pg_advisory_xact_lock(16755933);
SELECT :'app_password' <> '' AND :'app_password' <> :'admin_password' AS distinct_password \gset
\if :distinct_password
\else
  DO $$ BEGIN RAISE EXCEPTION 'Choose a distinct catalogue application password'; END $$;
\endif
SELECT 'CREATE ROLE aimer_kb_app' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'aimer_kb_app') \gexec
ALTER ROLE aimer_kb_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'app_password';

-- Apply the same schema as native installations, under the maintenance identity.
\i /catalog-schema.sql
REVOKE ALL ON DATABASE :"DBNAME" FROM aimer_kb_app;
GRANT CONNECT, TEMPORARY ON DATABASE :"DBNAME" TO aimer_kb_app;
REVOKE ALL ON SCHEMA kb, omop FROM aimer_kb_app;
GRANT USAGE ON SCHEMA kb, omop TO aimer_kb_app;
REVOKE ALL ON ALL TABLES IN SCHEMA kb, omop FROM aimer_kb_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA kb, omop TO aimer_kb_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA kb, omop TO aimer_kb_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA kb, omop GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO aimer_kb_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA kb, omop GRANT USAGE, SELECT ON SEQUENCES TO aimer_kb_app;

-- Check effective privileges, including memberships, ownership and PUBLIC grants.
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_auth_members WHERE member = 'aimer_kb_app'::regrole)
       OR has_database_privilege('aimer_kb_app', current_database(), 'CREATE')
       OR EXISTS (SELECT FROM pg_namespace WHERE nspname IN ('kb', 'omop', 'public')
                  AND has_schema_privilege('aimer_kb_app', oid, 'CREATE'))
       OR EXISTS (SELECT FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                  WHERE n.nspname IN ('kb', 'omop') AND c.relowner = 'aimer_kb_app'::regrole) THEN
        RAISE EXCEPTION 'The catalogue application role has unexpected ownership, membership or CREATE rights';
    END IF;
END $$;
-- These were dedicated service logins on the catalogue instance. Their existing
-- object ownership is preserved. Clients migrate during the Compose rollout.
SELECT format('ALTER ROLE %I NOLOGIN', rolname) FROM pg_roles
WHERE rolname IN ('aimer_kb_writer', 'aimer_kb_reader') AND rolcanlogin \gexec
COMMIT;
