from __future__ import annotations

import uuid

import pytest

from zieros_firewall.domain.trust.entities import ScoreDimension, TrustScore
from zieros_firewall.domain.trust.value_objects import (
    DEFAULT_WEIGHTS,
    ScoreRecommendation,
    ScoreWeight,
)


class TestScoreWeight:
    def test_valid(self) -> None:
        sw = ScoreWeight("privacy", 0.25)
        assert sw.dimension == "privacy"
        assert sw.weight == 0.25

    def test_invalid_weight(self) -> None:
        with pytest.raises(ValueError, match="between 0.0 and 1.0"):
            ScoreWeight("x", 1.5)

    def test_default_weights_sum_to_one(self) -> None:
        total = sum(w.weight for w in DEFAULT_WEIGHTS)
        assert total == pytest.approx(1.0)


class TestScoreDimension:
    def test_weighted_score(self) -> None:
        d = ScoreDimension(name="privacy", score=80.0, weight=0.25)
        assert d.weighted_score == pytest.approx(20.0)


class TestTrustScore:
    def test_overall_score_perfect(self) -> None:
        ts = TrustScore(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
        )
        assert ts.overall_score == pytest.approx(100.0)

    def test_overall_score_mixed(self) -> None:
        ts = TrustScore(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
            privacy_score=50.0,
            security_score=50.0,
            compliance_score=50.0,
            business_sensitivity_score=50.0,
            ai_readiness_score=50.0,
            data_quality_score=50.0,
        )
        assert ts.overall_score == pytest.approx(50.0)

    def test_recommendation_safe(self) -> None:
        ts = TrustScore(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
        )
        assert ts.recommendation == ScoreRecommendation.SAFE

    def test_recommendation_caution(self) -> None:
        ts = TrustScore(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
            privacy_score=70.0,
            security_score=70.0,
            compliance_score=70.0,
            business_sensitivity_score=70.0,
            ai_readiness_score=70.0,
            data_quality_score=70.0,
        )
        assert ts.recommendation == ScoreRecommendation.CAUTION

    def test_recommendation_high_risk(self) -> None:
        ts = TrustScore(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
            privacy_score=40.0,
            security_score=40.0,
            compliance_score=40.0,
            business_sensitivity_score=40.0,
            ai_readiness_score=40.0,
            data_quality_score=40.0,
        )
        assert ts.recommendation == ScoreRecommendation.HIGH_RISK

    def test_recommendation_blocked(self) -> None:
        ts = TrustScore(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
            privacy_score=10.0,
            security_score=10.0,
            compliance_score=10.0,
            business_sensitivity_score=10.0,
            ai_readiness_score=10.0,
            data_quality_score=10.0,
        )
        assert ts.recommendation == ScoreRecommendation.BLOCKED

    def test_dimensions_count(self) -> None:
        ts = TrustScore(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
        )
        assert len(ts.dimensions) == 6
