-- PostgreSQL Database Schema
-- SENTINEL - AI-Powered Digital Fraud & Threat Intelligence Platform
-- Version: 1.0
-- Date: 2026-12-13
-- Target: PostgreSQL 15+

-- ============================================================================
-- EXTENSIONS
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "btree_gin";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- ============================================================================
-- ENUMS
-- ============================================================================

CREATE TYPE user_role AS ENUM ('admin', 'analyst', 'viewer');
CREATE TYPE case_status AS ENUM ('open', 'triage', 'investigating', 'closed', 'false_positive');
CREATE TYPE risk_level AS ENUM ('critical', 'high', 'medium', 'low', 'informational');
CREATE TYPE evidence_type AS ENUM ('url', 'email', 'sms', 'transaction', 'file', 'indicator', 'raw_text');
CREATE TYPE analysis_module AS ENUM ('url_engine', 'message_engine', 'transaction_engine', 'graph_engine', 'risk_engine');
CREATE TYPE model_stage AS ENUM ('development', 'staging', 'production', 'archived');
CREATE TYPE audit_action AS ENUM ('create', 'read', 'update', 'delete', 'login', 'logout', 'export', 'promote_model', 'feedback');

-- ============================================================================
-- CORE TABLES
-- ============================================================================

-- Users and Authentication
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,  -- Argon2id
    full_name VARCHAR(255) NOT NULL,
    role user_role NOT NULL DEFAULT 'viewer',
    is_active BOOLEAN NOT NULL DEFAULT true,
    mfa_secret VARCHAR(255),  -- TOTP secret (encrypted)
    mfa_enabled BOOLEAN NOT NULL DEFAULT false,
    last_login TIMESTAMPTZ,
    failed_login_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_active ON users(is_active);

-- Refresh Tokens (stored as hashes)
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,  -- SHA-256 of refresh token
    user_agent TEXT,
    ip_address INET,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_expires ON refresh_tokens(expires_at);
CREATE INDEX idx_refresh_tokens_token_hash ON refresh_tokens(token_hash);

-- API Keys for service-to-service auth
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    key_hash VARCHAR(255) NOT NULL UNIQUE,  -- SHA-256
    prefix VARCHAR(8) NOT NULL,  -- First 8 chars for identification
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    scopes TEXT[] NOT NULL DEFAULT '{}',
    last_used_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_api_keys_user ON api_keys(user_id);
CREATE INDEX idx_api_keys_prefix ON api_keys(prefix);

-- ============================================================================
-- CASE MANAGEMENT
-- ============================================================================

CREATE TABLE cases (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_number VARCHAR(50) NOT NULL UNIQUE,  -- Human-readable: SNT-2026-000001
    title VARCHAR(500),
    description TEXT,
    creator_id UUID NOT NULL REFERENCES users(id),
    assignee_id UUID REFERENCES users(id),
    status case_status NOT NULL DEFAULT 'open',
    risk_level risk_level,
    risk_score NUMERIC(5,2),  -- 0-100
    risk_assessment JSONB,  -- Full risk breakdown
    tags TEXT[] NOT NULL DEFAULT '{}',
    priority INTEGER NOT NULL DEFAULT 0,  -- Higher = more urgent
    due_date TIMESTAMPTZ,
    closed_at TIMESTAMPTZ,
    closed_by UUID REFERENCES users(id),
    closure_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cases_creator ON cases(creator_id);
CREATE INDEX idx_cases_assignee ON cases(assignee_id);
CREATE INDEX idx_cases_status ON cases(status);
CREATE INDEX idx_cases_risk_level ON cases(risk_level);
CREATE INDEX idx_cases_created ON cases(created_at DESC);
CREATE INDEX idx_cases_tags ON cases USING GIN(tags);
CREATE INDEX idx_cases_number ON cases(case_number);

-- Evidence submitted to cases
CREATE TABLE evidence (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    evidence_type evidence_type NOT NULL,
    source VARCHAR(100) NOT NULL,  -- 'user_upload', 'api', 'threat_feed', 'manual'
    raw_content JSONB NOT NULL,  -- Original submitted data
    normalized_content JSONB,  -- Processed/normalized form
    provenance JSONB NOT NULL DEFAULT '{}',  -- Chain of custody, collection metadata
    file_path VARCHAR(500),  -- If file uploaded
    file_hash VARCHAR(128),  -- SHA-256 of file
    file_size BIGINT,
    mime_type VARCHAR(100),
    submitted_by UUID NOT NULL REFERENCES users(id),
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ,
    processing_status VARCHAR(50) NOT NULL DEFAULT 'pending',  -- pending, processing, completed, failed
    processing_error TEXT
);

CREATE INDEX idx_evidence_case ON evidence(case_id);
CREATE INDEX idx_evidence_type ON evidence(evidence_type);
CREATE INDEX idx_evidence_submitted ON evidence(submitted_at DESC);
CREATE INDEX idx_evidence_status ON evidence(processing_status);
CREATE INDEX idx_evidence_provenance ON evidence USING GIN(provenance);

-- Analysis results for evidence
CREATE TABLE analysis_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    evidence_id UUID NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    module_name analysis_module NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    model_type VARCHAR(50),  -- 'logistic_regression', 'xgboost', 'distilbert', etc.
    prediction JSONB NOT NULL,  -- {label: "phishing", probability: 0.92, ...}
    confidence NUMERIC(5,4) NOT NULL,  -- 0-1
    indicators JSONB NOT NULL DEFAULT '[]',  -- Array of detected indicators
    evidence JSONB NOT NULL DEFAULT '[]',  -- Supporting evidence for prediction
    feature_vector JSONB,  -- Input features for debugging/reproducibility
    processing_time_ms INTEGER NOT NULL,
    warnings JSONB NOT NULL DEFAULT '[]',
    analyzed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_analysis_evidence ON analysis_results(evidence_id);
CREATE INDEX idx_analysis_module ON analysis_results(module_name);
CREATE INDEX idx_analysis_model_version ON analysis_results(model_version);
CREATE INDEX idx_analysis_analyzed ON analysis_results(analyzed_at DESC);

-- Analyst notes on cases
CREATE TABLE analyst_notes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    author_id UUID NOT NULL REFERENCES users(id),
    content TEXT NOT NULL,  -- Markdown supported
    note_type VARCHAR(50) NOT NULL DEFAULT 'general',  -- general, finding, hypothesis, action_item
    metadata JSONB NOT NULL DEFAULT '{}',  -- Mentions, tags, linked entities
    is_private BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_notes_case ON analyst_notes(case_id);
CREATE INDEX idx_notes_author ON analyst_notes(author_id);
CREATE INDEX idx_notes_type ON analyst_notes(note_type);
CREATE INDEX idx_notes_created ON analyst_notes(created_at DESC);

-- Case timeline events (automated + manual)
CREATE TABLE case_timeline (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    event_type VARCHAR(100) NOT NULL,  -- evidence_added, analysis_completed, note_added, status_changed, etc.
    event_title VARCHAR(255) NOT NULL,
    event_description TEXT,
    actor_id UUID REFERENCES users(id),  -- NULL for system events
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_timeline_case ON case_timeline(case_id);
CREATE INDEX idx_timeline_type ON case_timeline(event_type);
CREATE INDEX idx_timeline_created ON case_timeline(created_at DESC);

-- Case-Graph entity links (which graph entities are part of this investigation)
CREATE TABLE case_graph_entities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    entity_type VARCHAR(50) NOT NULL,  -- email, url, domain, ip, file_hash, account, transaction
    entity_value VARCHAR(500) NOT NULL,  -- Canonical value
    entity_properties JSONB NOT NULL DEFAULT '{}',
    linked_by UUID NOT NULL REFERENCES users(id),
    linked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    link_reason VARCHAR(255),  -- Why this entity was linked
    UNIQUE(case_id, entity_type, entity_value)
);

CREATE INDEX idx_case_graph_case ON case_graph_entities(case_id);
CREATE INDEX idx_case_graph_entity ON case_graph_entities(entity_type, entity_value);

-- Generated reports
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    generated_by UUID NOT NULL REFERENCES users(id),
    format VARCHAR(20) NOT NULL,  -- 'pdf', 'json', 'html'
    title VARCHAR(255) NOT NULL,
    file_path VARCHAR(500),  -- Storage path
    file_size BIGINT,
    content_hash VARCHAR(128),  -- SHA-256 for integrity
    report_config JSONB NOT NULL DEFAULT '{}',  -- What sections included
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_reports_case ON reports(case_id);
CREATE INDEX idx_reports_generated ON reports(generated_at DESC);

-- ============================================================================
-- THREAT INTELLIGENCE
-- ============================================================================

CREATE TABLE threat_indicators (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    indicator_type VARCHAR(50) NOT NULL,  -- 'url', 'domain', 'ip', 'file_hash', 'email', 'cidr', 'mutex', 'registry_key'
    value VARCHAR(500) NOT NULL,
    normalized_value VARCHAR(500) NOT NULL,  -- Canonical form for matching
    source VARCHAR(100) NOT NULL,  -- 'phishtank', 'openphish', 'urlhaus', 'stix_feed', 'manual'
    source_reference VARCHAR(500),  -- URL or ID in source
    stix_object JSONB,  -- Full STIX 2.1 object if available
    confidence NUMERIC(4,3) NOT NULL DEFAULT 0.5,  -- 0-1
    severity VARCHAR(20),  -- 'critical', 'high', 'medium', 'low'
    tags TEXT[] NOT NULL DEFAULT '{}',
    malware_families TEXT[] NOT NULL DEFAULT '{}',
    threat_actors TEXT[] NOT NULL DEFAULT '{}',
    campaigns TEXT[] NOT NULL DEFAULT '{}',
    first_seen TIMESTAMPTZ NOT NULL,
    last_seen TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ,  -- TTL for auto-expiration
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(indicator_type, normalized_value, source)
);

CREATE INDEX idx_ti_type_value ON threat_indicators(indicator_type, normalized_value);
CREATE INDEX idx_ti_source ON threat_indicators(source);
CREATE INDEX idx_ti_active ON threat_indicators(is_active);
CREATE INDEX idx_ti_expires ON threat_indicators(expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX idx_ti_tags ON threat_indicators USING GIN(tags);
CREATE INDEX idx_ti_malware ON threat_indicators USING GIN(malware_families);
CREATE INDEX idx_ti_actors ON threat_indicators USING GIN(threat_actors);
CREATE INDEX idx_ti_first_seen ON threat_indicators(first_seen DESC);
CREATE INDEX idx_ti_last_seen ON threat_indicators(last_seen DESC);

-- Threat intelligence feed configurations
CREATE TABLE threat_feeds (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL UNIQUE,
    feed_type VARCHAR(50) NOT NULL,  -- 'phishtank', 'openphish', 'urlhaus', 'stix', 'taxii'
    url VARCHAR(500) NOT NULL,
    auth_config JSONB,  -- Encrypted credentials
    schedule_cron VARCHAR(100),  -- e.g., '*/15 * * * *'
    is_enabled BOOLEAN NOT NULL DEFAULT true,
    last_fetched_at TIMESTAMPTZ,
    last_success_at TIMESTAMPTZ,
    last_error TEXT,
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    config JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_feeds_enabled ON threat_feeds(is_enabled);

-- ============================================================================
-- MODEL MANAGEMENT (MLOps)
-- ============================================================================

CREATE TABLE model_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    module_name analysis_module NOT NULL,
    version VARCHAR(50) NOT NULL,  -- Semantic version: MAJOR.MINOR.PATCH
    model_type VARCHAR(50) NOT NULL,  -- 'logistic_regression', 'xgboost', 'distilbert', 'isolation_forest', etc.
    framework VARCHAR(50),  -- 'sklearn', 'xgboost', 'pytorch', 'tensorflow', 'onnx'
    hyperparameters JSONB NOT NULL DEFAULT '{}',
    training_config JSONB NOT NULL DEFAULT '{}',  -- Dataset, splits, preprocessing
    metrics JSONB NOT NULL DEFAULT '{}',  -- {precision: 0.92, recall: 0.89, f1: 0.90, pr_auc: 0.94, roc_auc: 0.97}
    evaluation_dataset VARCHAR(100),  -- Name/version of test dataset
    evaluation_date TIMESTAMPTZ,
    mlflow_run_id VARCHAR(100),
    mlflow_experiment_id VARCHAR(100),
    artifact_path VARCHAR(500),  -- Path to model artifacts
    stage model_stage NOT NULL DEFAULT 'development',
    promoted_by UUID REFERENCES users(id),
    promoted_at TIMESTAMPTZ,
    deprecated_at TIMESTAMPTZ,
    deprecation_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(module_name, version)
);

CREATE INDEX idx_model_module ON model_versions(module_name);
CREATE INDEX idx_model_stage ON model_versions(stage);
CREATE INDEX idx_model_version ON model_versions(module_name, version);
CREATE INDEX idx_model_mlflow ON model_versions(mlflow_run_id);

-- Model deployment tracking
CREATE TABLE model_deployments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_version_id UUID NOT NULL REFERENCES model_versions(id),
    environment VARCHAR(50) NOT NULL,  -- 'development', 'staging', 'production'
    deployed_by UUID NOT NULL REFERENCES users(id),
    deployed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    rolled_back_at TIMESTAMPTZ,
    rolled_back_by UUID REFERENCES users(id),
    rollback_reason TEXT,
    is_active BOOLEAN NOT NULL DEFAULT true,
    config JSONB NOT NULL DEFAULT '{}'  -- Runtime config: batch_size, threshold, etc.
);

CREATE INDEX idx_deployment_model ON model_deployments(model_version_id);
CREATE INDEX idx_deployment_env ON model_deployments(environment, is_active);

-- Prediction logs for monitoring
CREATE TABLE prediction_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_result_id UUID NOT NULL REFERENCES analysis_results(id) ON DELETE CASCADE,
    module_name analysis_module NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    input_features JSONB NOT NULL,
    prediction JSONB NOT NULL,
    confidence NUMERIC(5,4) NOT NULL,
    latency_ms INTEGER NOT NULL,
    request_metadata JSONB NOT NULL DEFAULT '{}',  -- user_id, case_id, source_ip
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Create monthly partitions (example for 2026)
CREATE TABLE prediction_logs_2026_12 PARTITION OF prediction_logs
    FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
CREATE TABLE prediction_logs_2027_01 PARTITION OF prediction_logs
    FOR VALUES FROM ('2027-01-01') TO ('2027-02-01');

CREATE INDEX idx_pred_logs_module ON prediction_logs(module_name);
CREATE INDEX idx_pred_logs_version ON prediction_logs(model_version);
CREATE INDEX idx_pred_logs_created ON prediction_logs(created_at DESC);

-- Data drift monitoring results
CREATE TABLE drift_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    module_name analysis_module NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    drift_type VARCHAR(50) NOT NULL,  -- 'feature_drift', 'target_drift', 'concept_drift'
    feature_name VARCHAR(100),
    drift_score NUMERIC(6,4) NOT NULL,  -- PSI, KS-statistic, etc.
    threshold NUMERIC(6,4) NOT NULL,
    is_drift_detected BOOLEAN NOT NULL,
    reference_period_start TIMESTAMPTZ NOT NULL,
    reference_period_end TIMESTAMPTZ NOT NULL,
    current_period_start TIMESTAMPTZ NOT NULL,
    current_period_end TIMESTAMPTZ NOT NULL,
    details JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_drift_module ON drift_reports(module_name);
CREATE INDEX idx_drift_version ON drift_reports(model_version);
CREATE INDEX idx_drift_detected ON drift_reports(is_drift_detected);
CREATE INDEX idx_drift_created ON drift_reports(created_at DESC);

-- ============================================================================
-- AUDIT LOGGING
-- ============================================================================

CREATE TABLE audit_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),  -- NULL for system/anonymous
    action audit_action NOT NULL,
    resource_type VARCHAR(50) NOT NULL,  -- 'case', 'evidence', 'model', 'user', 'indicator', etc.
    resource_id UUID,
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    user_agent TEXT,
    request_id UUID,  -- Correlation ID
    success BOOLEAN NOT NULL DEFAULT true,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
) PARTITION BY RANGE (created_at);

CREATE TABLE audit_events_2026_12 PARTITION OF audit_events
    FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
CREATE TABLE audit_events_2027_01 PARTITION OF audit_events
    FOR VALUES FROM ('2027-01-01') TO ('2027-02-01');

CREATE INDEX idx_audit_user ON audit_events(user_id);
CREATE INDEX idx_audit_action ON audit_events(action);
CREATE INDEX idx_audit_resource ON audit_events(resource_type, resource_id);
CREATE INDEX idx_audit_created ON audit_events(created_at DESC);
CREATE INDEX idx_audit_request ON audit_events(request_id);

-- ============================================================================
-- ANALYST FEEDBACK (for model improvement)
-- ============================================================================

CREATE TABLE analyst_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_result_id UUID NOT NULL REFERENCES analysis_results(id) ON DELETE CASCADE,
    analyst_id UUID NOT NULL REFERENCES users(id),
    feedback_type VARCHAR(50) NOT NULL,  -- 'false_positive', 'false_negative', 'correct', 'uncertain'
    true_label VARCHAR(100),  -- What the analyst believes is correct
    confidence VARCHAR(20),  -- 'high', 'medium', 'low'
    reasoning TEXT,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_feedback_analysis ON analyst_feedback(analysis_result_id);
CREATE INDEX idx_feedback_analyst ON analyst_feedback(analyst_id);
CREATE INDEX idx_feedback_type ON analyst_feedback(feedback_type);
CREATE INDEX idx_feedback_created ON analyst_feedback(created_at DESC);

-- ============================================================================
-- SYSTEM CONFIGURATION
-- ============================================================================

CREATE TABLE system_config (
    key VARCHAR(100) PRIMARY KEY,
    value JSONB NOT NULL,
    description TEXT,
    is_sensitive BOOLEAN NOT NULL DEFAULT false,
    updated_by UUID REFERENCES users(id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Default configurations
INSERT INTO system_config (key, value, description) VALUES
('url_analysis.max_redirects', '5', 'Maximum redirects to follow'),
('url_analysis.timeout_seconds', '10', 'Request timeout for URL fetching'),
('url_analysis.max_response_size_mb', '5', 'Maximum response size'),
('message_analysis.max_body_length', '50000', 'Maximum email body length to analyze'),
('transaction_analysis.min_transactions_for_profile', '10', 'Minimum transactions to build behavioral profile'),
('graph_analytics.max_neighbors', '100', 'Max neighbors to return in expansion'),
('risk_engine.default_thresholds', '{"critical": 80, "high": 60, "medium": 40, "low": 20}', 'Risk level thresholds'),
('auth.access_token_ttl_minutes', '15', 'JWT access token TTL'),
('auth.refresh_token_ttl_days', '7', 'Refresh token TTL'),
('auth.max_concurrent_sessions', '5', 'Max concurrent sessions per user'),
('rate_limit.anonymous_rpm', '20', 'Requests per minute for anonymous'),
('rate_limit.authenticated_rpm', '100', 'Requests per minute for authenticated'),
('rate_limit.analysis_rpm', '10', 'Analysis requests per minute');

-- ============================================================================
-- TRIGGERS FOR updated_at
-- ============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_cases_updated_at BEFORE UPDATE ON cases
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_threat_indicators_updated_at BEFORE UPDATE ON threat_indicators
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_threat_feeds_updated_at BEFORE UPDATE ON threat_feeds
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_model_versions_updated_at BEFORE UPDATE ON model_versions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_system_config_updated_at BEFORE UPDATE ON system_config
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- ROW LEVEL SECURITY (RLS) POLICIES
-- ============================================================================

ALTER TABLE cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE analysis_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE analyst_notes ENABLE ROW LEVEL SECURITY;
ALTER TABLE case_timeline ENABLE ROW LEVEL SECURITY;
ALTER TABLE case_graph_entities ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;

-- Users can see cases they created, are assigned to, or have access via role
CREATE POLICY cases_select_policy ON cases
    FOR SELECT USING (
        creator_id = current_user_id() OR
        assignee_id = current_user_id() OR
        current_user_role() = 'admin'
    );

CREATE POLICY cases_insert_policy ON cases
    FOR INSERT WITH CHECK (creator_id = current_user_id());

CREATE POLICY cases_update_policy ON cases
    FOR UPDATE USING (
        creator_id = current_user_id() OR
        assignee_id = current_user_id() OR
        current_user_role() = 'admin'
    );

-- Evidence follows case permissions
CREATE POLICY evidence_select_policy ON evidence
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM cases c
            WHERE c.id = evidence.case_id
            AND (c.creator_id = current_user_id() OR c.assignee_id = current_user_id() OR current_user_role() = 'admin')
        )
    );

-- Similar policies for other tables...

-- ============================================================================
-- VIEWS FOR COMMON QUERIES
-- ============================================================================

-- Case summary with aggregated info
CREATE VIEW case_summary AS
SELECT
    c.*,
    u1.email AS creator_email,
    u1.full_name AS creator_name,
    u2.email AS assignee_email,
    u2.full_name AS assignee_name,
    COUNT(DISTINCT e.id) AS evidence_count,
    COUNT(DISTINCT ar.id) AS analysis_count,
    MAX(ar.analyzed_at) AS last_analysis_at,
    COUNT(DISTINCT an.id) AS notes_count
FROM cases c
LEFT JOIN users u1 ON c.creator_id = u1.id
LEFT JOIN users u2 ON c.assignee_id = u2.id
LEFT JOIN evidence e ON c.id = e.case_id
LEFT JOIN analysis_results ar ON e.id = ar.evidence_id
LEFT JOIN analyst_notes an ON c.id = an.case_id
GROUP BY c.id, u1.id, u2.id;

-- Model performance summary
CREATE VIEW model_performance_summary AS
SELECT
    mv.module_name,
    mv.version,
    mv.model_type,
    mv.stage,
    mv.metrics->>'precision' AS precision,
    mv.metrics->>'recall' AS recall,
    mv.metrics->>'f1' AS f1,
    mv.metrics->>'pr_auc' AS pr_auc,
    mv.metrics->>'roc_auc' AS roc_auc,
    mv.evaluation_date,
    mv.promoted_at,
    COUNT(pl.id) AS prediction_count_7d,
    AVG(pl.latency_ms)::numeric(10,2) AS avg_latency_ms_7d
FROM model_versions mv
LEFT JOIN prediction_logs pl ON mv.module_name = pl.module_name
    AND mv.version = pl.model_version
    AND pl.created_at > NOW() - INTERVAL '7 days'
WHERE mv.stage IN ('staging', 'production')
GROUP BY mv.id
ORDER BY mv.module_name, mv.version;

-- Threat indicator matches for evidence
CREATE VIEW evidence_threat_matches AS
SELECT
    e.id AS evidence_id,
    e.case_id,
    e.evidence_type,
    ti.id AS indicator_id,
    ti.indicator_type,
    ti.value,
    ti.source,
    ti.confidence,
    ti.severity,
    ti.malware_families,
    ti.threat_actors
FROM evidence e
JOIN threat_indicators ti ON (
    (e.evidence_type = 'url' AND ti.indicator_type = 'url' AND ti.normalized_value = e.normalized_content->>'normalized_url')
    OR (e.evidence_type = 'email' AND ti.indicator_type = 'email' AND ti.normalized_value = LOWER(e.normalized_content->>'from_addr'))
    OR (e.evidence_type = 'transaction' AND ti.indicator_type = 'ip' AND ti.normalized_value = e.normalized_content->>'counterparty_ip')
)
WHERE ti.is_active = true
AND (ti.expires_at IS NULL OR ti.expires_at > NOW());

-- ============================================================================
-- FUNCTIONS
-- ============================================================================

-- Get current user ID from JWT claims (set by middleware)
CREATE OR REPLACE FUNCTION current_user_id()
RETURNS UUID AS $$
BEGIN
    RETURN current_setting('app.current_user_id', true)::UUID;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE OR REPLACE FUNCTION current_user_role()
RETURNS user_role AS $$
BEGIN
    RETURN current_setting('app.current_user_role', true)::user_role;
EXCEPTION
    WHEN OTHERS THEN
        RETURN 'viewer';
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Generate next case number
CREATE OR REPLACE FUNCTION generate_case_number()
RETURNS VARCHAR(50) AS $$
DECLARE
    year_part VARCHAR(4) := TO_CHAR(NOW(), 'YYYY');
    seq_num INTEGER;
    new_number VARCHAR(50);
BEGIN
    SELECT COALESCE(MAX(
        (SUBSTRING(case_number FROM 'SNT-\d{4}-(\d{6})'))::INTEGER
    ), 0) + 1 INTO seq_num
    FROM cases
    WHERE case_number LIKE 'SNT-' || year_part || '-%';

    new_number := 'SNT-' || year_part || '-' || LPAD(seq_num::TEXT, 6, '0');
    RETURN new_number;
END;
$$ LANGUAGE plpgsql;

-- Auto-generate case_number on insert
CREATE OR REPLACE FUNCTION set_case_number()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.case_number IS NULL THEN
        NEW.case_number := generate_case_number();
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_set_case_number
    BEFORE INSERT ON cases
    FOR EACH ROW EXECUTE FUNCTION set_case_number();

-- ============================================================================
-- GRANTS
-- ============================================================================

-- Application role (created at deploy time)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO sentinel_app;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO sentinel_app;
-- GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO sentinel_app;

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================