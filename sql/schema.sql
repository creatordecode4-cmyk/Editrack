-- Asthma research platform - Phase 1 schema (data foundation).
-- Plain SQLite. Every table that holds chemical data carries provenance:
-- source database, source record ID, source release version, retrieval time.
-- All timestamps are UTC, ISO-8601.

-- One row per source file that was downloaded and loaded.
CREATE TABLE IF NOT EXISTS ingestion_log (
    ingestion_id            INTEGER PRIMARY KEY,
    source_db               TEXT NOT NULL,      -- e.g. 'ChEMBL'
    source_version          TEXT NOT NULL,      -- e.g. '37'
    file_name               TEXT NOT NULL,
    download_url            TEXT NOT NULL,
    sha256                  TEXT NOT NULL,      -- computed locally from the file on disk
    sha256_expected         TEXT,               -- published by the source; NULL if none published
    sha256_expected_source  TEXT,               -- URL the expected checksum was read from
    file_size_bytes         INTEGER NOT NULL,
    retrieved_at            TEXT NOT NULL,      -- when the download finished
    rows_loaded             INTEGER,            -- rows inserted into the staging table
    rows_in_file            INTEGER,            -- data rows counted independently in the file
    rows_expected           INTEGER,            -- figure from the source release notes
    rows_expected_source    TEXT,               -- where that figure was read from
    count_check             TEXT NOT NULL DEFAULT 'not_checked'
        CHECK (count_check IN ('not_checked', 'match', 'mismatch')),
    count_check_note        TEXT,
    loaded_at               TEXT,
    UNIQUE (source_db, source_version, file_name, sha256)
);

-- Staging table: chembl_NN_chemreps.txt.gz, unmodified, one row per source row.
CREATE TABLE IF NOT EXISTS source_chembl_chemreps (
    source_row_number   INTEGER PRIMARY KEY,    -- 1-based data row in the file (header not counted)
    chembl_id           TEXT NOT NULL,
    canonical_smiles    TEXT,
    standard_inchi      TEXT,
    standard_inchi_key  TEXT,
    ingestion_id        INTEGER NOT NULL REFERENCES ingestion_log (ingestion_id)
);
CREATE INDEX IF NOT EXISTS idx_chemreps_chembl_id ON source_chembl_chemreps (chembl_id);

-- One row per distinct structure. Identity is the full 27-character InChIKey
-- computed locally with RDKit from the source SMILES (never the source's own key).
-- Salts, free bases and stereoisomers are separate rows; see compound_relationships.
CREATE TABLE IF NOT EXISTS compounds (
    compound_id         INTEGER PRIMARY KEY,
    inchikey            TEXT NOT NULL UNIQUE CHECK (length(inchikey) = 27),
    inchikey_skeleton   TEXT NOT NULL CHECK (length(inchikey_skeleton) = 14),
    created_at          TEXT NOT NULL
);
-- "Same connectivity, different stereochemistry / isotopes / charge state".
CREATE INDEX IF NOT EXISTS idx_compounds_skeleton ON compounds (inchikey_skeleton);

-- Which source record(s) each compound came from.
CREATE TABLE IF NOT EXISTS compound_source_records (
    compound_id         INTEGER NOT NULL REFERENCES compounds (compound_id),
    source_db           TEXT NOT NULL,
    source_record_id    TEXT NOT NULL,
    source_version      TEXT NOT NULL,
    retrieved_at        TEXT NOT NULL,
    PRIMARY KEY (source_db, source_record_id, source_version)
);
CREATE INDEX IF NOT EXISTS idx_csr_compound ON compound_source_records (compound_id);

-- Every field value, with its own provenance. A missing value is stored as
-- value = NULL together with null_reason - never as a guess.
-- derivation is NULL for a value copied verbatim from the source record, and
-- names the tool and version for a value computed locally from that record.
CREATE TABLE IF NOT EXISTS compound_properties (
    property_id         INTEGER PRIMARY KEY,
    compound_id         INTEGER NOT NULL REFERENCES compounds (compound_id),
    field_name          TEXT NOT NULL,
    value               TEXT,
    null_reason         TEXT,
    source_db           TEXT NOT NULL,
    source_record_id    TEXT NOT NULL,
    source_version      TEXT NOT NULL,
    retrieved_at        TEXT NOT NULL,
    derivation          TEXT,
    CHECK (value IS NOT NULL OR null_reason IS NOT NULL),
    UNIQUE (compound_id, field_name, source_db, source_record_id, source_version)
);
CREATE INDEX IF NOT EXISTS idx_props_compound ON compound_properties (compound_id, field_name);
CREATE INDEX IF NOT EXISTS idx_props_field_value ON compound_properties (field_name, value);

-- Links between separate compound records. Records are never merged.
--   standardises_to           : A's standardised parent structure IS compound B
--                               (e.g. A is a salt, B is the free base / parent).
--   same_standardised_parent  : A and B standardise to the same parent structure
--                               (e.g. two different salts of one base).
--   same_connectivity         : A and B share the 14-character InChIKey skeleton
--                               but differ in the full key (stereo, isotopes, charge).
CREATE TABLE IF NOT EXISTS compound_relationships (
    relationship_id     INTEGER PRIMARY KEY,
    compound_id_a       INTEGER NOT NULL REFERENCES compounds (compound_id),
    compound_id_b       INTEGER NOT NULL REFERENCES compounds (compound_id),
    relationship_type   TEXT NOT NULL
        CHECK (relationship_type IN
               ('standardises_to', 'same_standardised_parent', 'same_connectivity')),
    evidence            TEXT NOT NULL,      -- the shared key that justifies the link
    derivation          TEXT NOT NULL,      -- tool and version that produced it
    created_at          TEXT NOT NULL,
    CHECK (compound_id_a <> compound_id_b),
    UNIQUE (compound_id_a, compound_id_b, relationship_type)
);

-- Disagreements between a source value and the locally computed value.
-- Recorded, never silently resolved.
CREATE TABLE IF NOT EXISTS identity_conflicts (
    conflict_id         INTEGER PRIMARY KEY,
    source_db           TEXT NOT NULL,
    source_record_id    TEXT NOT NULL,
    source_version      TEXT NOT NULL,
    conflict_type       TEXT NOT NULL,      -- see docs/standardisation.md
    source_value        TEXT,
    local_value         TEXT,
    detail              TEXT,
    derivation          TEXT NOT NULL,
    detected_at         TEXT NOT NULL,
    UNIQUE (source_db, source_record_id, source_version, conflict_type)
);
CREATE INDEX IF NOT EXISTS idx_conflicts_record ON identity_conflicts (source_record_id);

-- One row per source record that identity resolution has looked at.
--   clean    : local InChIKey computed and equal to the source InChIKey
--   conflict : local InChIKey computed, but a row exists in identity_conflicts
--   failed   : no local InChIKey could be computed; no compound was created
CREATE TABLE IF NOT EXISTS identity_resolution_log (
    source_db               TEXT NOT NULL,
    source_record_id        TEXT NOT NULL,
    source_version          TEXT NOT NULL,
    status                  TEXT NOT NULL CHECK (status IN ('clean', 'conflict', 'failed')),
    failure_reason          TEXT,
    standardisation_status  TEXT CHECK (standardisation_status IN ('ok', 'failed')),
    standardisation_note    TEXT,
    compound_id             INTEGER REFERENCES compounds (compound_id),
    resolved_at             TEXT NOT NULL,
    PRIMARY KEY (source_db, source_record_id, source_version)
);
