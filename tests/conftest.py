from __future__ import annotations

import uuid

import pytest

from zieros_firewall.domain.analysis.entities import AnalysisReport, SensitiveDataFinding
from zieros_firewall.domain.analysis.value_objects import (
    BusinessCategory,
    Confidence,
    RegulatoryFlag,
    SensitiveCategory,
    SensitiveDataType,
    SensitivityLevel,
)
from zieros_firewall.domain.decision.entities import FirewallVerdict
from zieros_firewall.domain.decision.value_objects import FirewallDecision
from zieros_firewall.domain.ingestion.entities import InformationAsset
from zieros_firewall.domain.ingestion.value_objects import FileType, SHA256Hash
from zieros_firewall.domain.pipeline.entities import PipelineExecution
from zieros_firewall.domain.policy.entities import Policy, PolicyRule
from zieros_firewall.domain.policy.value_objects import (
    ActionType,
    ConditionOperator,
    PolicyAction,
    PolicyCondition,
)
from zieros_firewall.domain.risk_assessment.entities import RiskAssessment
from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel
from zieros_firewall.domain.trust.entities import TrustScore


@pytest.fixture
def sample_asset_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture
def sample_execution_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture
def sample_hash() -> SHA256Hash:
    return SHA256Hash("a" * 64)


@pytest.fixture
def sample_asset(sample_hash: SHA256Hash) -> InformationAsset:
    return InformationAsset(
        file_name="test_data.xlsx",
        file_type=FileType.XLSX,
        file_hash=sample_hash,
        file_size_bytes=1024,
        row_count=100,
    )


@pytest.fixture
def sample_pipeline(sample_asset: InformationAsset) -> PipelineExecution:
    return PipelineExecution(asset_id=sample_asset.id)


@pytest.fixture
def sample_finding(sample_asset_id: uuid.UUID) -> SensitiveDataFinding:
    return SensitiveDataFinding(
        asset_id=sample_asset_id,
        column_index=0,
        column_name="dni",
        data_type=SensitiveDataType.PII_DNI,
        category=SensitiveCategory.PII,
        confidence=Confidence(0.95),
        detector_id="regex_detector",
        occurrence_count=5,
    )


@pytest.fixture
def sample_analysis_report(
    sample_asset_id: uuid.UUID,
    sample_execution_id: uuid.UUID,
    sample_finding: SensitiveDataFinding,
) -> AnalysisReport:
    return AnalysisReport(
        asset_id=sample_asset_id,
        execution_id=sample_execution_id,
        findings=[sample_finding],
        sensitivity_level=SensitivityLevel.CONFIDENTIAL,
        business_categories=[BusinessCategory.CUSTOMERS],
        regulatory_flags=[RegulatoryFlag.LOPD_GDD, RegulatoryFlag.RGPD],
        detectors_used=["regex_detector"],
        detection_duration_ms=150,
    )


@pytest.fixture
def sample_risk_assessment(
    sample_asset_id: uuid.UUID,
    sample_execution_id: uuid.UUID,
) -> RiskAssessment:
    return RiskAssessment(
        asset_id=sample_asset_id,
        execution_id=sample_execution_id,
        overall_risk=RiskLevel.MEDIUM,
    )


@pytest.fixture
def sample_policy() -> Policy:
    rule = PolicyRule(
        condition=PolicyCondition(
            field="sensitivity_level",
            operator=ConditionOperator.EQUALS,
            value="RESTRICTED",
        ),
        action=PolicyAction(type=ActionType.BLOCK),
        regulatory_reference="RGPD Art. 9",
    )
    return Policy(
        name="block_restricted",
        description="Block restricted data",
        priority=100,
        rules=[rule],
        regulatory_reference="LOPD-GDD",
    )


@pytest.fixture
def sample_verdict(
    sample_asset_id: uuid.UUID,
    sample_execution_id: uuid.UUID,
) -> FirewallVerdict:
    return FirewallVerdict(
        asset_id=sample_asset_id,
        execution_id=sample_execution_id,
        overall_decision=FirewallDecision.PROTECT,
        rationale=["PII detected, applying anonymization"],
    )


@pytest.fixture
def sample_trust_score(
    sample_asset_id: uuid.UUID,
    sample_execution_id: uuid.UUID,
) -> TrustScore:
    return TrustScore(
        asset_id=sample_asset_id,
        execution_id=sample_execution_id,
        privacy_score=85.0,
        security_score=95.0,
        compliance_score=80.0,
        business_sensitivity_score=70.0,
        ai_readiness_score=90.0,
        data_quality_score=88.0,
    )
