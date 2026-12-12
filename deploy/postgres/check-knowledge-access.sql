\set ON_ERROR_STOP on
BEGIN READ ONLY;
DO $$
DECLARE capability record;
BEGIN
    IF current_user <> 'aimer_kb_app' THEN
        RAISE EXCEPTION 'Connect as the shared catalogue login to check its effective privileges';
    END IF;
    FOR capability IN
        SELECT * FROM (VALUES
            ('catalogue read', has_table_privilege('kb.catalog', 'SELECT'), true),
            ('catalogue insert', has_table_privilege('kb.catalog', 'INSERT'), true),
            ('catalogue update', has_table_privilege('kb.catalog', 'UPDATE'), true),
            ('catalogue delete', has_table_privilege('kb.catalog', 'DELETE'), true),
            ('vocabulary import', has_table_privilege('omop.concept', 'INSERT'), true),
            ('temporary tables', has_database_privilege(current_database(), 'TEMPORARY'), true),
            ('create schemas', has_database_privilege(current_database(), 'CREATE'), false),
            ('create in kb', has_schema_privilege('kb', 'CREATE'), false),
            ('create in omop', has_schema_privilege('omop', 'CREATE'), false),
            ('create in public', has_schema_privilege('public', 'CREATE'), false),
            ('truncate catalogue', has_table_privilege('kb.catalog', 'TRUNCATE'), false),
            ('delegate writes', has_table_privilege('kb.catalog', 'INSERT WITH GRANT OPTION'), false),
            ('cluster administration', (SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls
                                       FROM pg_roles WHERE rolname = current_user), false)
        ) AS checks(operation, permitted, expected)
    LOOP
        IF capability.permitted IS DISTINCT FROM capability.expected THEN
            RAISE EXCEPTION 'Unexpected privilege for % (expected %)', capability.operation, capability.expected;
        END IF;
        RAISE NOTICE '% = %', capability.operation, capability.permitted;
    END LOOP;
END $$;
COMMIT;
