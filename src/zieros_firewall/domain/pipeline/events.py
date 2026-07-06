from __future__ import annotations

import uuid
from dataclasses import dataclass

from zieros_firewall.domain.shared.domain_event import DomainEvent


@dataclass(frozen=True)
class PipelineStarted(DomainEvent):
    execution_id: uuid.UUID = uuid.UUID(int=0)
    asset_id: uuid.UUID = uuid.UUID(int=0)


@dataclass(frozen=True)
class PipelineCompleted(DomainEvent):
    execution_id: uuid.UUID = uuid.UUID(int=0)
    duration_ms: int = 0


@dataclass(frozen=True)
class PipelineFailed(DomainEvent):
    execution_id: uuid.UUID = uuid.UUID(int=0)
    error: str = ""
    failed_step: str = ""
