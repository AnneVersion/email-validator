-- Email Validator Database Schema
-- Database: email_validator, user: postgres, pw: postgres

CREATE TABLE IF NOT EXISTS email_checks (
    id SERIAL PRIMARY KEY,
    email VARCHAR(320) NOT NULL,
    -- Validation results
    is_valid BOOLEAN,
    score INTEGER CHECK (score >= 0 AND score <= 100),
    -- Individual checks
    syntax_valid BOOLEAN,
    syntax_error VARCHAR(255),
    domain_exists BOOLEAN,
    domain VARCHAR(255),
    mx_records JSONB,
    mx_valid BOOLEAN,
    smtp_valid BOOLEAN,
    smtp_response VARCHAR(255),
    is_disposable BOOLEAN,
    is_role_based BOOLEAN,
    is_free_provider BOOLEAN,
    provider_name VARCHAR(100),
    is_catch_all BOOLEAN,
    has_spf BOOLEAN,
    has_dkim BOOLEAN,
    has_dmarc BOOLEAN,
    spf_record TEXT,
    dmarc_record TEXT,
    has_gravatar BOOLEAN,
    typo_suggestion VARCHAR(320),
    -- Metadata
    check_source VARCHAR(50) DEFAULT 'web',
    batch_id UUID,
    -- SCD Type 2 fields
    geldig_van TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    geldig_tot TIMESTAMP,
    is_actueel BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_email ON email_checks(email);
CREATE INDEX IF NOT EXISTS idx_email_actueel ON email_checks(email, is_actueel) WHERE is_actueel = TRUE;
CREATE INDEX IF NOT EXISTS idx_batch ON email_checks(batch_id) WHERE batch_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_geldig ON email_checks(geldig_van, geldig_tot);

CREATE TABLE IF NOT EXISTS bulk_uploads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255),
    total_count INTEGER,
    processed_count INTEGER DEFAULT 0,
    valid_count INTEGER DEFAULT 0,
    invalid_count INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
