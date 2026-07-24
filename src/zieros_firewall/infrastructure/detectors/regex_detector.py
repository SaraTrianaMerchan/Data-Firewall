from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Any

from zieros_firewall.domain.analysis.detector import Detector
from zieros_firewall.domain.analysis.entities import SensitiveDataFinding
from zieros_firewall.domain.analysis.value_objects import (
    Confidence,
    LOPDCategory,
    SensitiveCategory,
    SensitiveDataType,
)


@dataclass(frozen=True)
class PatternSpec:
    pattern: re.Pattern[str]
    data_type: SensitiveDataType
    category: SensitiveCategory
    confidence: float
    lopd_category: LOPDCategory | None = None
    validator: str | None = None


def _validate_dni(value: str) -> bool:
    letters = "TRWAGMYFPDXBNJZSQVHLCKE"
    match = re.fullmatch(r"(\d{8})([A-Z])", value.strip().upper())
    if not match:
        return False
    number, letter = int(match.group(1)), match.group(2)
    return letters[number % 23] == letter


def _validate_nie(value: str) -> bool:
    letters = "TRWAGMYFPDXBNJZSQVHLCKE"
    match = re.fullmatch(r"([XYZ])(\d{7})([A-Z])", value.strip().upper())
    if not match:
        return False
    prefix_map = {"X": "0", "Y": "1", "Z": "2"}
    number = int(prefix_map[match.group(1)] + match.group(2))
    return letters[number % 23] == match.group(3)


def _validate_iban_es(value: str) -> bool:
    cleaned = value.replace(" ", "").replace("-", "").upper()
    if not re.fullmatch(r"ES\d{22}", cleaned):
        return False
    rearranged = cleaned[4:] + cleaned[:4]
    numeric = ""
    for ch in rearranged:
        numeric += str(ord(ch) - 55) if ch.isalpha() else ch
    return int(numeric) % 97 == 1


def _validate_credit_card(value: str) -> bool:
    cleaned = re.sub(r"[\s\-]", "", value)
    if not cleaned.isdigit() or len(cleaned) < 13 or len(cleaned) > 19:
        return False
    digits = [int(d) for d in cleaned]
    checksum = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


VALIDATORS: dict[str, Any] = {
    "dni": _validate_dni,
    "nie": _validate_nie,
    "iban_es": _validate_iban_es,
    "credit_card": _validate_credit_card,
}

PATTERNS: list[PatternSpec] = [
    PatternSpec(
        pattern=re.compile(r"\b\d{8}[A-Za-z]\b"),
        data_type=SensitiveDataType.PII_DNI,
        category=SensitiveCategory.PII,
        confidence=0.95,
        lopd_category=LOPDCategory.BASIC_PII,
        validator="dni",
    ),
    PatternSpec(
        pattern=re.compile(r"\b[XYZxyz]\d{7}[A-Za-z]\b"),
        data_type=SensitiveDataType.PII_NIE,
        category=SensitiveCategory.PII,
        confidence=0.95,
        lopd_category=LOPDCategory.BASIC_PII,
        validator="nie",
    ),
    PatternSpec(
        pattern=re.compile(r"\b[A-Z]{1,2}\d{6,9}\b"),
        data_type=SensitiveDataType.PII_PASSPORT,
        category=SensitiveCategory.PII,
        confidence=0.60,
        lopd_category=LOPDCategory.BASIC_PII,
    ),
    PatternSpec(
        pattern=re.compile(r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b"),
        data_type=SensitiveDataType.PII_EMAIL,
        category=SensitiveCategory.PII,
        confidence=0.99,
        lopd_category=LOPDCategory.BASIC_PII,
    ),
    PatternSpec(
        pattern=re.compile(r"\b(?:\+34|0034)?[\s\-]?[6-9]\d{2}[\s\-]?\d{3}[\s\-]?\d{3}\b"),
        data_type=SensitiveDataType.PII_PHONE,
        category=SensitiveCategory.PII,
        confidence=0.85,
        lopd_category=LOPDCategory.BASIC_PII,
    ),
    PatternSpec(
        pattern=re.compile(r"\bES\d{2}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{2}[\s\-]?\d{10}\b", re.IGNORECASE),
        data_type=SensitiveDataType.FINANCIAL_IBAN,
        category=SensitiveCategory.FINANCIAL,
        confidence=0.95,
        validator="iban_es",
    ),
    PatternSpec(
        pattern=re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2})[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{1,4}\b"),
        data_type=SensitiveDataType.FINANCIAL_CREDIT_CARD,
        category=SensitiveCategory.FINANCIAL,
        confidence=0.90,
        validator="credit_card",
    ),
    PatternSpec(
        pattern=re.compile(
            r"(?i)\b(?:sk_live|sk_test|pk_live|pk_test|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z\-_]{35})"
            r"[a-zA-Z0-9_\-]{10,}\b"
        ),
        data_type=SensitiveDataType.SECRET_API_KEY,
        category=SensitiveCategory.CREDENTIALS,
        confidence=0.90,
    ),
    PatternSpec(
        pattern=re.compile(r"(?i)\b(?:ghp_|gho_|github_pat_|xox[bpoas]\-|eyJ)[a-zA-Z0-9_\-\.]{20,}\b"),
        data_type=SensitiveDataType.SECRET_TOKEN,
        category=SensitiveCategory.CREDENTIALS,
        confidence=0.90,
    ),
    PatternSpec(
        pattern=re.compile(r"(?i)(?:password|passwd|pwd|contraseña)\s*[:=]\s*\S+"),
        data_type=SensitiveDataType.SECRET_PASSWORD,
        category=SensitiveCategory.CREDENTIALS,
        confidence=0.80,
    ),
    PatternSpec(
        pattern=re.compile(r"-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----"),
        data_type=SensitiveDataType.SECRET_PRIVATE_KEY,
        category=SensitiveCategory.CREDENTIALS,
        confidence=0.99,
    ),
]


def _mask_sample(value: str) -> str:
    """Mask a sensitive match so the raw value never leaves the analysis step."""
    if len(value) <= 4:
        return "*" * len(value)
    visible = min(3, len(value) - 4)
    return value[:visible] + "*" * (len(value) - visible - 2) + value[-2:]


class RegexDetector(Detector):
    @property
    def detector_id(self) -> str:
        return "regex_detector"

    @property
    def supported_types(self) -> list[str]:
        return [p.data_type.value for p in PATTERNS]

    def detect(
        self,
        cell_value: Any,
        column_name: str,
        column_index: int,
        row_index: int,
        asset_id: uuid.UUID,
    ) -> list[SensitiveDataFinding]:
        if cell_value is None:
            return []
        text = str(cell_value)
        if not text.strip():
            return []

        findings: list[SensitiveDataFinding] = []
        for spec in PATTERNS:
            matches = spec.pattern.findall(text)
            if not matches:
                continue

            confidence = spec.confidence
            if spec.validator:
                validate_fn = VALIDATORS[spec.validator]
                valid_matches = [m for m in matches if validate_fn(m)]
                if not valid_matches:
                    continue
                matches = valid_matches
                confidence = min(confidence + 0.04, 1.0)

            findings.append(
                SensitiveDataFinding(
                    asset_id=asset_id,
                    column_index=column_index,
                    column_name=column_name,
                    row_indices=[row_index],
                    data_type=spec.data_type,
                    category=spec.category,
                    confidence=Confidence(confidence),
                    detector_id=self.detector_id,
                    sample_match=_mask_sample(matches[0][:50]),
                    occurrence_count=len(matches),
                    lopd_category=spec.lopd_category,
                )
            )
        return findings
