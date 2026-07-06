from __future__ import annotations

from enum import Enum


class ExecutionStatus(str, Enum):
    STARTED = "STARTED"
    ANALYZING = "ANALYZING"
    ASSESSING_RISK = "ASSESSING_RISK"
    DECIDING = "DECIDING"
    PROTECTING = "PROTECTING"
    SCORING = "SCORING"
    GENERATING_PASSPORT = "GENERATING_PASSPORT"
    DELIVERING = "DELIVERING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class StepStatus(str, Enum):
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
