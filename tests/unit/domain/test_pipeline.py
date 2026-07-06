from __future__ import annotations

import uuid
from datetime import UTC, datetime

from zieros_firewall.domain.pipeline.entities import PipelineExecution, PipelineStep
from zieros_firewall.domain.pipeline.value_objects import ExecutionStatus, StepStatus


class TestPipelineStep:
    def test_complete(self) -> None:
        step = PipelineStep(step_name="analysis", started_at=datetime.now(UTC))
        step.complete()
        assert step.status == StepStatus.COMPLETED
        assert step.completed_at is not None
        assert step.duration_ms is not None

    def test_fail(self) -> None:
        step = PipelineStep(step_name="analysis", started_at=datetime.now(UTC))
        step.fail()
        assert step.status == StepStatus.FAILED
        assert step.completed_at is not None


class TestPipelineExecution:
    def _make_pipeline(self) -> PipelineExecution:
        return PipelineExecution(asset_id=uuid.uuid4())

    def test_creation(self) -> None:
        p = self._make_pipeline()
        assert p.status == ExecutionStatus.STARTED
        assert p.steps_completed == []
        assert p.current_step is None
        assert p.error is None
        assert p.duration_ms is None

    def test_step_lifecycle(self) -> None:
        p = self._make_pipeline()
        step = p.start_step("ingestion")
        assert p.current_step == "ingestion"
        p.complete_step(step)
        assert p.current_step is None
        assert len(p.steps_completed) == 1
        assert p.steps_completed[0].status == StepStatus.COMPLETED

    def test_fail_step(self) -> None:
        p = self._make_pipeline()
        step = p.start_step("analysis")
        p.fail_step(step)
        assert p.steps_completed[0].status == StepStatus.FAILED
        assert p.current_step is None

    def test_mark_completed(self) -> None:
        p = self._make_pipeline()
        p.mark_completed()
        assert p.status == ExecutionStatus.COMPLETED
        assert p.completed_at is not None
        assert p.duration_ms is not None

    def test_mark_failed(self) -> None:
        p = self._make_pipeline()
        p.mark_failed("timeout")
        assert p.status == ExecutionStatus.FAILED
        assert p.error == "timeout"
        assert p.completed_at is not None

    def test_advance_to(self) -> None:
        p = self._make_pipeline()
        p.advance_to(ExecutionStatus.ANALYZING)
        assert p.status == ExecutionStatus.ANALYZING

    def test_is_aggregate_root(self) -> None:
        p = self._make_pipeline()
        assert hasattr(p, "collect_events")
