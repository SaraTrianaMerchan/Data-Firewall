from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from zieros_firewall.domain.pipeline.value_objects import ExecutionStatus, StepStatus
from zieros_firewall.domain.shared.aggregate_root import AggregateRoot


@dataclass
class PipelineStep:
    step_name: str
    started_at: datetime
    completed_at: datetime | None = None
    duration_ms: int | None = None
    status: StepStatus = StepStatus.COMPLETED

    def complete(self) -> None:
        self.completed_at = datetime.now(UTC)
        self.duration_ms = int((self.completed_at - self.started_at).total_seconds() * 1000)
        self.status = StepStatus.COMPLETED

    def fail(self) -> None:
        self.completed_at = datetime.now(UTC)
        self.duration_ms = int((self.completed_at - self.started_at).total_seconds() * 1000)
        self.status = StepStatus.FAILED


class PipelineExecution(AggregateRoot):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID,
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.status = ExecutionStatus.STARTED
        self.started_at = datetime.now(UTC)
        self.completed_at: datetime | None = None
        self.steps_completed: list[PipelineStep] = []
        self.current_step: str | None = None
        self.error: str | None = None

    @property
    def duration_ms(self) -> int | None:
        if self.completed_at is None:
            return None
        return int((self.completed_at - self.started_at).total_seconds() * 1000)

    def start_step(self, step_name: str) -> PipelineStep:
        self.current_step = step_name
        step = PipelineStep(step_name=step_name, started_at=datetime.now(UTC))
        return step

    def complete_step(self, step: PipelineStep) -> None:
        step.complete()
        self.steps_completed.append(step)
        self.current_step = None

    def fail_step(self, step: PipelineStep) -> None:
        step.fail()
        self.steps_completed.append(step)
        self.current_step = None

    def advance_to(self, status: ExecutionStatus) -> None:
        self.status = status

    def mark_completed(self) -> None:
        self.status = ExecutionStatus.COMPLETED
        self.completed_at = datetime.now(UTC)

    def mark_failed(self, error: str) -> None:
        self.status = ExecutionStatus.FAILED
        self.error = error
        self.completed_at = datetime.now(UTC)
