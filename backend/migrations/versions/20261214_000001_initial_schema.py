"""initial_schema

Revision ID: 20261214_000001
Revises:
Create Date: 2026-12-14 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20261214_000001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enums
    user_role = sa.Enum('admin', 'analyst', 'viewer', name='user_role')
    case_status = sa.Enum('open', 'triage', 'investigating', 'closed', 'false_positive', name='case_status')
    risk_level = sa.Enum('critical', 'high', 'medium', 'low', 'informational', name='risk_level')
    evidence_type = sa.Enum('url', 'email', 'sms', 'transaction', 'file', 'indicator', 'raw_text', name='evidence_type')
    analysis_module = sa.Enum('url_engine', 'message_engine', 'transaction_engine', 'graph_engine', 'risk_engine', name='analysis_module')
    model_stage = sa.Enum('development', 'staging', 'production', 'archived', name='model_stage')
    audit_action = sa.Enum('create', 'read', 'update', 'delete', 'login', 'logout', 'export', 'promote_model', 'feedback', name='audit_action')

    user_role.create(op.get_bind(), checkfirst=True)
    case_status.create(op.get_bind(), checkfirst=True)
    risk_level.create(op.get_bind(), checkfirst=True)
    evidence_type.create(op.get_bind(), checkfirst=True)
    analysis_module.create(op.get_bind(), checkfirst=True)
    model_stage.create(op.get_bind(), checkfirst=True)
    audit_action.create(op.get_bind(), checkfirst=True)

    # users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=False),
        sa.Column('role', user_role, nullable=False, server_default='viewer'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('mfa_secret', sa.String(255), nullable=True),
        sa.Column('mfa_enabled', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
        sa.Column('failed_login_attempts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_users_email', 'users', ['email'])
    op.create_index('ix_users_role', 'users', ['role'])
    op.create_index('ix_users_active', 'users', ['is_active'])

    # refresh_tokens table
    op.create_table(
        'refresh_tokens',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('token_hash', sa.String(255), nullable=False),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('ip_address', postgresql.INET(), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_refresh_tokens_user', 'refresh_tokens', ['user_id'])
    op.create_index('ix_refresh_tokens_expires', 'refresh_tokens', ['expires_at'])
    op.create_index('ix_refresh_tokens_token_hash', 'refresh_tokens', ['token_hash'])

    # api_keys table
    op.create_table(
        'api_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('key_hash', sa.String(255), nullable=False, unique=True),
        sa.Column('prefix', sa.String(8), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('scopes', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_api_keys_user', 'api_keys', ['user_id'])
    op.create_index('ix_api_keys_prefix', 'api_keys', ['prefix'])

    # cases table
    op.create_table(
        'cases',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('case_number', sa.String(50), nullable=False, unique=True),
        sa.Column('title', sa.String(500), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('creator_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('assignee_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('status', case_status, nullable=False, server_default='open'),
        sa.Column('risk_level', risk_level, nullable=True),
        sa.Column('risk_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('risk_assessment', postgresql.JSONB(), nullable=True),
        sa.Column('tags', postgresql.ARRAY(sa.Text()), nullable=False, server_default='{}'),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('due_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('closed_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('closure_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_cases_creator', 'cases', ['creator_id'])
    op.create_index('ix_cases_assignee', 'cases', ['assignee_id'])
    op.create_index('ix_cases_status', 'cases', ['status'])
    op.create_index('ix_cases_risk_level', 'cases', ['risk_level'])
    op.create_index('ix_cases_created', 'cases', ['created_at'])
    op.create_index('ix_cases_tags', 'cases', ['tags'], postgresql_using='gin')
    op.create_index('ix_cases_number', 'cases', ['case_number'])

    # evidence table
    op.create_table(
        'evidence',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('cases.id', ondelete='CASCADE'), nullable=False),
        sa.Column('evidence_type', evidence_type, nullable=False),
        sa.Column('source', sa.String(100), nullable=False),
        sa.Column('raw_content', postgresql.JSONB(), nullable=False),
        sa.Column('normalized_content', postgresql.JSONB(), nullable=True),
        sa.Column('provenance', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('file_path', sa.String(500), nullable=True),
        sa.Column('file_hash', sa.String(128), nullable=True),
        sa.Column('file_size', sa.BigInteger(), nullable=True),
        sa.Column('mime_type', sa.String(100), nullable=True),
        sa.Column('submitted_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('processing_status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('processing_error', sa.Text(), nullable=True),
    )
    op.create_index('ix_evidence_case', 'evidence', ['case_id'])
    op.create_index('ix_evidence_type', 'evidence', ['evidence_type'])
    op.create_index('ix_evidence_submitted', 'evidence', ['submitted_at'])
    op.create_index('ix_evidence_status', 'evidence', ['processing_status'])
    op.create_index('ix_evidence_provenance', 'evidence', ['provenance'], postgresql_using='gin')

    # analysis_results table
    op.create_table(
        'analysis_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('evidence_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evidence.id', ondelete='CASCADE'), nullable=False),
        sa.Column('module_name', analysis_module, nullable=False),
        sa.Column('model_version', sa.String(50), nullable=False),
        sa.Column('model_type', sa.String(50), nullable=True),
        sa.Column('prediction', postgresql.JSONB(), nullable=False),
        sa.Column('confidence', sa.Numeric(5, 4), nullable=False),
        sa.Column('indicators', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('evidence', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('feature_vector', postgresql.JSONB(), nullable=True),
        sa.Column('processing_time_ms', sa.Integer(), nullable=False),
        sa.Column('warnings', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('analyzed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_analysis_evidence', 'analysis_results', ['evidence_id'])
    op.create_index('ix_analysis_module', 'analysis_results', ['module_name'])
    op.create_index('ix_analysis_model_version', 'analysis_results', ['model_version'])
    op.create_index('ix_analysis_analyzed', 'analysis_results', ['analyzed_at'])

    # threat_indicators table
    op.create_table(
        'threat_indicators',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('indicator_type', sa.String(50), nullable=False),
        sa.Column('value', sa.String(500), nullable=False),
        sa.Column('normalized_value', sa.String(500), nullable=False),
        sa.Column('source', sa.String(100), nullable=False),
        sa.Column('source_reference', sa.String(500), nullable=True),
        sa.Column('stix_object', postgresql.JSONB(), nullable=True),
        sa.Column('confidence', sa.Numeric(4, 3), nullable=False, server_default='0.5'),
        sa.Column('severity', sa.String(20), nullable=True),
        sa.Column('tags', postgresql.ARRAY(sa.Text()), nullable=False, server_default='{}'),
        sa.Column('malware_families', postgresql.ARRAY(sa.Text()), nullable=False, server_default='{}'),
        sa.Column('threat_actors', postgresql.ARRAY(sa.Text()), nullable=False, server_default='{}'),
        sa.Column('campaigns', postgresql.ARRAY(sa.Text()), nullable=False, server_default='{}'),
        sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False),
        sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.UniqueConstraint('indicator_type', 'normalized_value', 'source', name='uq_indicator_source'),
    )
    op.create_index('ix_ti_type_value', 'threat_indicators', ['indicator_type', 'normalized_value'])
    op.create_index('ix_ti_source', 'threat_indicators', ['source'])
    op.create_index('ix_ti_active', 'threat_indicators', ['is_active'])
    op.create_index('ix_ti_expires', 'threat_indicators', ['expires_at'], postgresql_where=sa.text('expires_at IS NOT NULL'))
    op.create_index('ix_ti_tags', 'threat_indicators', ['tags'], postgresql_using='gin')
    op.create_index('ix_ti_malware', 'threat_indicators', ['malware_families'], postgresql_using='gin')
    op.create_index('ix_ti_actors', 'threat_indicators', ['threat_actors'], postgresql_using='gin')
    op.create_index('ix_ti_first_seen', 'threat_indicators', ['first_seen'])
    op.create_index('ix_ti_last_seen', 'threat_indicators', ['last_seen'])

    # threat_feeds table
    op.create_table(
        'threat_feeds',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('feed_type', sa.String(50), nullable=False),
        sa.Column('url', sa.String(500), nullable=False),
        sa.Column('auth_config', postgresql.JSONB(), nullable=True),
        sa.Column('schedule_cron', sa.String(100), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_fetched_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_success_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('consecutive_failures', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('config', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_feeds_enabled', 'threat_feeds', ['is_enabled'])

    # model_versions table
    op.create_table(
        'model_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('module_name', analysis_module, nullable=False),
        sa.Column('version', sa.String(50), nullable=False),
        sa.Column('model_type', sa.String(50), nullable=False),
        sa.Column('framework', sa.String(50), nullable=True),
        sa.Column('hyperparameters', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('training_config', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('metrics', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('evaluation_dataset', sa.String(100), nullable=True),
        sa.Column('evaluation_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('mlflow_run_id', sa.String(100), nullable=True),
        sa.Column('mlflow_experiment_id', sa.String(100), nullable=True),
        sa.Column('artifact_path', sa.String(500), nullable=True),
        sa.Column('stage', model_stage, nullable=False, server_default='development'),
        sa.Column('promoted_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('promoted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('deprecated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('deprecation_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.UniqueConstraint('module_name', 'version', name='uq_model_module_version'),
    )
    op.create_index('ix_model_module', 'model_versions', ['module_name'])
    op.create_index('ix_model_stage', 'model_versions', ['stage'])
    op.create_index('ix_model_version', 'model_versions', ['module_name', 'version'])
    op.create_index('ix_model_mlflow', 'model_versions', ['mlflow_run_id'])

    # model_deployments table
    op.create_table(
        'model_deployments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('model_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('model_versions.id'), nullable=False),
        sa.Column('environment', sa.String(50), nullable=False),
        sa.Column('deployed_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('deployed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('rolled_back_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('rolled_back_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('rollback_reason', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('config', postgresql.JSONB(), nullable=False, server_default='{}'),
    )
    op.create_index('ix_deployment_model', 'model_deployments', ['model_version_id'])
    op.create_index('ix_deployment_env', 'model_deployments', ['environment', 'is_active'])

    # prediction_logs table (partitioned)
    op.create_table(
        'prediction_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('analysis_result_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('analysis_results.id', ondelete='CASCADE'), nullable=False),
        sa.Column('module_name', analysis_module, nullable=False),
        sa.Column('model_version', sa.String(50), nullable=False),
        sa.Column('input_features', postgresql.JSONB(), nullable=False),
        sa.Column('prediction', postgresql.JSONB(), nullable=False),
        sa.Column('confidence', sa.Numeric(5, 4), nullable=False),
        sa.Column('latency_ms', sa.Integer(), nullable=False),
        sa.Column('request_metadata', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        postgresql_partition_by='RANGE (created_at)',
    )
    op.create_index('ix_pred_logs_module', 'prediction_logs', ['module_name'])
    op.create_index('ix_pred_logs_version', 'prediction_logs', ['model_version'])
    op.create_index('ix_pred_logs_created', 'prediction_logs', ['created_at'])

    # Create partitions for prediction_logs (example for 2026-12 to 2027-01)
    op.execute("""
        CREATE TABLE prediction_logs_2026_12 PARTITION OF prediction_logs
        FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
    """)
    op.execute("""
        CREATE TABLE prediction_logs_2027_01 PARTITION OF prediction_logs
        FOR VALUES FROM ('2027-01-01') TO ('2027-02-01');
    """)

    # drift_reports table
    op.create_table(
        'drift_reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('module_name', analysis_module, nullable=False),
        sa.Column('model_version', sa.String(50), nullable=False),
        sa.Column('drift_type', sa.String(50), nullable=False),
        sa.Column('feature_name', sa.String(100), nullable=True),
        sa.Column('drift_score', sa.Numeric(6, 4), nullable=False),
        sa.Column('threshold', sa.Numeric(6, 4), nullable=False),
        sa.Column('is_drift_detected', sa.Boolean(), nullable=False),
        sa.Column('reference_period_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('reference_period_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('current_period_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('current_period_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('details', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_drift_module', 'drift_reports', ['module_name'])
    op.create_index('ix_drift_version', 'drift_reports', ['model_version'])
    op.create_index('ix_drift_detected', 'drift_reports', ['is_drift_detected'])
    op.create_index('ix_drift_created', 'drift_reports', ['created_at'])

    # audit_events table (partitioned)
    op.create_table(
        'audit_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('action', audit_action, nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('old_values', postgresql.JSONB(), nullable=True),
        sa.Column('new_values', postgresql.JSONB(), nullable=True),
        sa.Column('ip_address', postgresql.INET(), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('request_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('success', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        postgresql_partition_by='RANGE (created_at)',
    )
    op.create_index('ix_audit_user', 'audit_events', ['user_id'])
    op.create_index('ix_audit_action', 'audit_events', ['action'])
    op.create_index('ix_audit_resource', 'audit_events', ['resource_type', 'resource_id'])
    op.create_index('ix_audit_created', 'audit_events', ['created_at'])
    op.create_index('ix_audit_request', 'audit_events', ['request_id'])

    # Create partitions for audit_events
    op.execute("""
        CREATE TABLE audit_events_2026_12 PARTITION OF audit_events
        FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
    """)
    op.execute("""
        CREATE TABLE audit_events_2027_01 PARTITION OF audit_events
        FOR VALUES FROM ('2027-01-01') TO ('2027-02-01');
    """)

    # analyst_feedback table
    op.create_table(
        'analyst_feedback',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('analysis_result_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('analysis_results.id', ondelete='CASCADE'), nullable=False),
        sa.Column('analyst_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('feedback_type', sa.String(50), nullable=False),
        sa.Column('true_label', sa.String(100), nullable=True),
        sa.Column('confidence', sa.String(20), nullable=True),
        sa.Column('reasoning', sa.Text(), nullable=True),
        sa.Column('metadata', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_feedback_analysis', 'analyst_feedback', ['analysis_result_id'])
    op.create_index('ix_feedback_analyst', 'analyst_feedback', ['analyst_id'])
    op.create_index('ix_feedback_type', 'analyst_feedback', ['feedback_type'])
    op.create_index('ix_feedback_created', 'analyst_feedback', ['created_at'])

    # analyst_notes table
    op.create_table(
        'analyst_notes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('cases.id', ondelete='CASCADE'), nullable=False),
        sa.Column('author_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('note_type', sa.String(50), nullable=False, server_default='general'),
        sa.Column('metadata', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('is_private', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_notes_case', 'analyst_notes', ['case_id'])
    op.create_index('ix_notes_author', 'analyst_notes', ['author_id'])
    op.create_index('ix_notes_type', 'analyst_notes', ['note_type'])
    op.create_index('ix_notes_created', 'analyst_notes', ['created_at'])

    # case_timeline table
    op.create_table(
        'case_timeline',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('cases.id', ondelete='CASCADE'), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('event_title', sa.String(255), nullable=False),
        sa.Column('event_description', sa.Text(), nullable=True),
        sa.Column('actor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('metadata', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_timeline_case', 'case_timeline', ['case_id'])
    op.create_index('ix_timeline_type', 'case_timeline', ['event_type'])
    op.create_index('ix_timeline_created', 'case_timeline', ['created_at'])

    # case_graph_entities table
    op.create_table(
        'case_graph_entities',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('cases.id', ondelete='CASCADE'), nullable=False),
        sa.Column('entity_type', sa.String(50), nullable=False),
        sa.Column('entity_value', sa.String(500), nullable=False),
        sa.Column('entity_properties', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('linked_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('linked_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('link_reason', sa.String(255), nullable=True),
        sa.UniqueConstraint('case_id', 'entity_type', 'entity_value', name='uq_case_entity'),
    )
    op.create_index('ix_case_graph_case', 'case_graph_entities', ['case_id'])
    op.create_index('ix_case_graph_entity', 'case_graph_entities', ['entity_type', 'entity_value'])

    # reports table
    op.create_table(
        'reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('cases.id', ondelete='CASCADE'), nullable=False),
        sa.Column('generated_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('format', sa.String(20), nullable=False),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('file_path', sa.String(500), nullable=True),
        sa.Column('file_size', sa.BigInteger(), nullable=True),
        sa.Column('content_hash', sa.String(128), nullable=True),
        sa.Column('report_config', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('generated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_reports_case', 'reports', ['case_id'])
    op.create_index('ix_reports_generated', 'reports', ['generated_at'])

    # system_config table
    op.create_table(
        'system_config',
        sa.Column('key', sa.String(100), primary_key=True),
        sa.Column('value', postgresql.JSONB(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_sensitive', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )

    # Create triggers for updated_at
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ language 'plpgsql';
    """)

    for table in ['users', 'cases', 'threat_indicators', 'threat_feeds', 'model_versions', 'system_config']:
        op.execute(f"""
            CREATE TRIGGER update_{table}_updated_at
                BEFORE UPDATE ON {table}
                FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
        """)

    # Function to generate case numbers
    op.execute("""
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
    """)

    # Trigger to auto-generate case_number
    op.execute("""
        CREATE OR REPLACE FUNCTION set_case_number()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.case_number IS NULL THEN
                NEW.case_number := generate_case_number();
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER trigger_set_case_number
            BEFORE INSERT ON cases
            FOR EACH ROW EXECUTE FUNCTION set_case_number();
    """)

    # RLS Policies
    op.execute("ALTER TABLE cases ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE evidence ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE analysis_results ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE analyst_notes ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE case_timeline ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE case_graph_entities ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE reports ENABLE ROW LEVEL SECURITY;")

    op.execute("""
        CREATE POLICY cases_select_policy ON cases
            FOR SELECT USING (
                creator_id = current_setting('app.current_user_id', true)::UUID OR
                assignee_id = current_setting('app.current_user_id', true)::UUID OR
                current_setting('app.current_user_role', true) = 'admin'
            );
    """)

    op.execute("""
        CREATE POLICY cases_insert_policy ON cases
            FOR INSERT WITH CHECK (creator_id = current_setting('app.current_user_id', true)::UUID);
    """)

    op.execute("""
        CREATE POLICY cases_update_policy ON cases
            FOR UPDATE USING (
                creator_id = current_setting('app.current_user_id', true)::UUID OR
                assignee_id = current_setting('app.current_user_id', true)::UUID OR
                current_setting('app.current_user_role', true) = 'admin'
            );
    """)

    op.execute("""
        CREATE POLICY evidence_select_policy ON evidence
            FOR SELECT USING (
                EXISTS (
                    SELECT 1 FROM cases c
                    WHERE c.id = evidence.case_id
                    AND (c.creator_id = current_setting('app.current_user_id', true)::UUID
                         OR c.assignee_id = current_setting('app.current_user_id', true)::UUID
                         OR current_setting('app.current_user_role', true) = 'admin')
                )
            );
    """)


def downgrade() -> None:
    # Drop RLS policies
    op.execute("DROP POLICY IF EXISTS cases_select_policy ON cases;")
    op.execute("DROP POLICY IF EXISTS cases_insert_policy ON cases;")
    op.execute("DROP POLICY IF EXISTS cases_update_policy ON cases;")
    op.execute("DROP POLICY IF EXISTS evidence_select_policy ON evidence;")

    # Drop triggers
    op.execute("DROP TRIGGER IF EXISTS trigger_set_case_number ON cases;")
    op.execute("DROP FUNCTION IF EXISTS set_case_number();")
    op.execute("DROP FUNCTION IF EXISTS generate_case_number();")
    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column();")

    # Drop tables in reverse order
    op.drop_table('system_config')
    op.drop_table('reports')
    op.drop_table('case_graph_entities')
    op.drop_table('case_timeline')
    op.drop_table('analyst_notes')
    op.drop_table('analyst_feedback')
    op.drop_table('audit_events')
    op.drop_table('drift_reports')
    op.drop_table('prediction_logs')
    op.drop_table('model_deployments')
    op.drop_table('model_versions')
    op.drop_table('threat_feeds')
    op.drop_table('threat_indicators')
    op.drop_table('analysis_results')
    op.drop_table('evidence')
    op.drop_table('cases')
    op.drop_table('api_keys')
    op.drop_table('refresh_tokens')
    op.drop_table('users')

    # Drop enums
    for enum_name in ['audit_action', 'model_stage', 'analysis_module', 'evidence_type', 'risk_level', 'case_status', 'user_role']:
        op.execute(f"DROP TYPE IF EXISTS {enum_name};")