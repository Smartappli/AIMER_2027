\set ON_ERROR_STOP on
\getenv writer_password KNOWLEDGE_WRITER_PASSWORD
\getenv reader_password KNOWLEDGE_READER_PASSWORD
\getenv admin_password PGPASSWORD
BEGIN;
SELECT pg_advisory_xact_lock(20271211);
SELECT :'reader_password' <> '' AND :'writer_password' <> '' AND :'reader_password' <> :'writer_password'
    AND :'admin_password' NOT IN (:'reader_password', :'writer_password') AS distinct_passwords \gset
\if :distinct_passwords
\else
  DO $$ BEGIN RAISE EXCEPTION 'Choose three distinct catalogue database passwords'; END $$;
\endif
SELECT format('CREATE ROLE %I', role_name) FROM (VALUES ('aimer_kb_writer'), ('aimer_kb_reader')) roles(role_name)
    WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = role_name) \gexec
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_auth_members WHERE member IN ('aimer_kb_reader'::regrole, 'aimer_kb_writer'::regrole)) THEN
        RAISE EXCEPTION 'A dedicated catalogue role already has role memberships';
    END IF;
END $$;
ALTER ROLE aimer_kb_writer LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'writer_password';
ALTER ROLE aimer_kb_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'reader_password';
GRANT CONNECT, CREATE ON DATABASE :"DBNAME" TO aimer_kb_writer;
GRANT CONNECT ON DATABASE :"DBNAME" TO aimer_kb_reader;
CREATE SCHEMA IF NOT EXISTS kb AUTHORIZATION aimer_kb_writer;
CREATE SCHEMA IF NOT EXISTS omop AUTHORIZATION aimer_kb_writer;
ALTER SCHEMA kb OWNER TO aimer_kb_writer;
ALTER SCHEMA omop OWNER TO aimer_kb_writer;
-- Transfer only catalogue tables and views created by the previous bootstrap account.
SELECT format('ALTER %s %I.%I OWNER TO aimer_kb_writer',
    CASE c.relkind WHEN 'v' THEN 'VIEW' WHEN 'S' THEN 'SEQUENCE' ELSE 'TABLE' END, n.nspname, c.relname)
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname IN ('kb', 'omop') AND c.relkind IN ('r','p','v','S') AND c.relowner = current_user::regrole
ORDER BY c.relkind = 'S' \gexec
GRANT USAGE ON SCHEMA kb, omop TO aimer_kb_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA kb, omop TO aimer_kb_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE aimer_kb_writer IN SCHEMA kb, omop GRANT SELECT ON TABLES TO aimer_kb_reader;
COMMIT;
