"""Initial schema: assets, reports, findings, risk assessments, pipeline executions.

Revision ID: 0001
Revises:
Create Date: 2026-07-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "information_assets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("file_name", sa.String(512), nullable=False),
        sa.Column("file_type", sa.String(16), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_information_assets_file_hash", "information_assets", ["file_hash"])
    op.create_index("ix_information_assets_status", "information_assets", ["status"])

    op.create_table(
        "analysis_reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "asset_id",
            sa.Uuid(),
            sa.ForeignKey("information_assets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("execution_id", sa.Uuid(), nullable=False),
        sa.Column("sensitivity_level", sa.String(32), nullable=False),
        sa.Column("business_categories", sa.JSON(), nullable=False),
        sa.Column("regulatory_flags", sa.JSON(), nullable=False),
        sa.Column("classification_rationale", sa.Text(), nullable=False),
        sa.Column("detectors_used", sa.JSON(), nullable=False),
        sa.Column("detection_duration_ms", sa.Integer(), nullable=False),
        sa.Column("schema_profile", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_analysis_reports_asset_id", "analysis_reports", ["asset_id"])
    op.create_index("ix_analysis_reports_execution_id", "analysis_reports", ["execution_id"])

    op.create_table(
        "sensitive_data_findings",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "report_id",
            sa.Uuid(),
            sa.ForeignKey("analysis_reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("column_index", sa.Integer(), nullable=False),
        sa.Column("column_name", sa.String(256), nullable=False),
        sa.Column("row_indices", sa.JSON(), nullable=False),
        sa.Column("data_type", sa.String(64), nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("detector_id", sa.String(64), nullable=False),
        sa.Column("sample_match", sa.String(64), nullable=True),
        sa.Column("occurrence_count", sa.Integer(), nullable=False),
        sa.Column("lopd_category", sa.String(32), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sensitive_data_findings_report_id", "sensitive_data_findings", ["report_id"])
    op.create_index("ix_sensitive_data_findings_asset_id", "sensitive_data_findings", ["asset_id"])

    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "asset_id",
            sa.Uuid(),
            sa.ForeignKey("information_assets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("execution_id", sa.Uuid(), nullable=False),
        sa.Column("overall_risk", sa.String(32), nullable=False),
        sa.Column("risk_factors", sa.JSON(), nullable=False),
        sa.Column("regulatory_risks", sa.JSON(), nullable=False),
        sa.Column("requires_dpia", sa.Boolean(), nullable=False),
        sa.Column("assessment_rationale", sa.Text(), nullable=False),
        sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_risk_assessments_asset_id", "risk_assessments", ["asset_id"])
    op.create_index("ix_risk_assessments_execution_id", "risk_assessments", ["execution_id"])

    op.create_table(
        "pipeline_executions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "asset_id",
            sa.Uuid(),
            sa.ForeignKey("information_assets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("steps", sa.JSON(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
    )
    op.create_index("ix_pipeline_executions_asset_id", "pipeline_executions", ["asset_id"])


def downgrade() -> None:
    op.drop_table("pipeline_executions")
    op.drop_table("risk_assessments")
    op.drop_table("sensitive_data_findings")
    op.drop_table("analysis_reports")
    op.drop_table("information_assets")
