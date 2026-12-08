CREATE SCHEMA IF NOT EXISTS kb;
CREATE SCHEMA IF NOT EXISTS omop;

CREATE TABLE IF NOT EXISTS kb.catalog (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    fingerprint text NOT NULL, collection text NOT NULL, projection bytea NOT NULL
);
CREATE TABLE IF NOT EXISTS kb.paper (
    pid text PRIMARY KEY, point uuid NOT NULL UNIQUE, title text NOT NULL,
    url text NOT NULL, metadata jsonb NOT NULL, terms tsvector NOT NULL
);
CREATE INDEX IF NOT EXISTS paper_terms ON kb.paper USING gin (terms);
CREATE TABLE IF NOT EXISTS kb.literature_watch (
    pid text PRIMARY KEY, title text NOT NULL, revision text NOT NULL, doi text NOT NULL DEFAULT '',
    status text NOT NULL DEFAULT 'queued'
        CHECK(status IN ('queued','unavailable','stored','indexed','no_text')),
    next_attempt timestamptz NOT NULL DEFAULT now(), seen_at timestamptz NOT NULL DEFAULT now(),
    sha256 text, pdf_url text, license text, license_source text, collection text,
    indexed_at timestamptz, last_error text
);
CREATE INDEX IF NOT EXISTS literature_watch_due ON kb.literature_watch(status,next_attempt);
CREATE TABLE IF NOT EXISTS kb.pdf_passage (
    pid text REFERENCES kb.literature_watch ON DELETE CASCADE,
    page integer NOT NULL CHECK(page>0), chunk integer NOT NULL,
    point uuid NOT NULL UNIQUE, passage text NOT NULL,
    terms tsvector GENERATED ALWAYS AS (to_tsvector('english',passage)) STORED,
    PRIMARY KEY(pid,page,chunk)
);
CREATE INDEX IF NOT EXISTS pdf_passage_words ON kb.pdf_passage USING gin(terms);
CREATE TABLE IF NOT EXISTS kb.model (
    id integer PRIMARY KEY, library text NOT NULL, model text NOT NULL,
    goal text NOT NULL, source text NOT NULL, UNIQUE(library, model)
);
CREATE INDEX IF NOT EXISTS model_name ON kb.model (lower(model) text_pattern_ops);
CREATE TABLE IF NOT EXISTS kb.citation (
    model_id integer REFERENCES kb.model ON DELETE CASCADE,
    pid text REFERENCES kb.paper ON DELETE CASCADE,
    relation text NOT NULL, source text NOT NULL, PRIMARY KEY(model_id, pid)
);
CREATE INDEX IF NOT EXISTS citation_paper ON kb.citation(pid);
CREATE TABLE IF NOT EXISTS kb.study_evidence (
    model_id integer NOT NULL, pid text NOT NULL, study_id text NOT NULL, card jsonb NOT NULL,
    PRIMARY KEY(model_id,pid,study_id),
    FOREIGN KEY(model_id,pid) REFERENCES kb.citation(model_id,pid) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS omop.vocabulary (
    vocabulary_id text PRIMARY KEY, vocabulary_name text NOT NULL, vocabulary_reference text,
    vocabulary_version text, vocabulary_concept_id integer NOT NULL
);
CREATE TABLE IF NOT EXISTS omop.concept (
    concept_id integer PRIMARY KEY, concept_name text NOT NULL, domain_id text NOT NULL,
    vocabulary_id text NOT NULL, concept_class_id text NOT NULL, standard_concept text,
    concept_code text NOT NULL, valid_start_date date NOT NULL, valid_end_date date NOT NULL,
    invalid_reason text
);
CREATE INDEX IF NOT EXISTS concept_code ON omop.concept(vocabulary_id, concept_code);
CREATE TABLE IF NOT EXISTS omop.concept_synonym (
    concept_id integer NOT NULL, concept_synonym_name text NOT NULL, language_concept_id integer NOT NULL
);
CREATE TABLE IF NOT EXISTS omop.concept_relationship (
    concept_id_1 integer NOT NULL, concept_id_2 integer NOT NULL, relationship_id text NOT NULL,
    valid_start_date date NOT NULL, valid_end_date date NOT NULL, invalid_reason text
);
CREATE INDEX IF NOT EXISTS concept_maps_to ON omop.concept_relationship(concept_id_1)
    WHERE relationship_id='Maps to' AND invalid_reason IS NULL;
CREATE TABLE IF NOT EXISTS omop.concept_ancestor (
    ancestor_concept_id integer NOT NULL, descendant_concept_id integer NOT NULL,
    min_levels_of_separation integer NOT NULL, max_levels_of_separation integer NOT NULL
);
CREATE INDEX IF NOT EXISTS concept_child ON omop.concept_ancestor(ancestor_concept_id)
    WHERE min_levels_of_separation=1;
CREATE TABLE IF NOT EXISTS kb.vocabulary_release (
    singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton), version text NOT NULL,
    fingerprint text NOT NULL, imported_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS kb.term (
    term text NOT NULL, concept_id integer NOT NULL, PRIMARY KEY(term,concept_id)
);
CREATE TABLE IF NOT EXISTS kb.mention (
    concept_id integer NOT NULL, pid text REFERENCES kb.paper ON DELETE CASCADE,
    PRIMARY KEY(concept_id,pid)
);
CREATE TABLE IF NOT EXISTS kb.graph_release (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    edition text NOT NULL, corpus text NOT NULL, vocabulary text NOT NULL, format integer NOT NULL
);
