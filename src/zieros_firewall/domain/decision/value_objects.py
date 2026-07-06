from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FirewallDecision(str, Enum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    PROTECT = "PROTECT"
    # Future (defined but not implemented in MVP)
    ALLOW_LOCAL_ONLY = "ALLOW_LOCAL_ONLY"
    ESCALATE = "ESCALATE"
    REQUIRE_DPO = "REQUIRE_DPO"
    REQUIRE_CISO = "REQUIRE_CISO"
    SANDBOX = "SANDBOX"
    EXPIRE = "EXPIRE"
    AUDIT_ENHANCED = "AUDIT_ENHANCED"


MVP_DECISIONS = {FirewallDecision.ALLOW, FirewallDecision.BLOCK, FirewallDecision.PROTECT}


@dataclass(frozen=True)
class ResolvedAction:
    action_type: str
    target_columns: list[int] = field(default_factory=list)
    parameters: dict[str, Any] = field(default_factory=dict)
    policy_id: str = ""
    regulatory_reference: str | None = None
