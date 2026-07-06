from __future__ import annotations

from enum import Enum


class ProtectionType(str, Enum):
    ANONYMIZE = "ANONYMIZE"
    MASK = "MASK"
    HASH = "HASH"
    REDACT = "REDACT"
    PSEUDONYMIZE = "PSEUDONYMIZE"
