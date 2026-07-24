from __future__ import annotations

import uuid

import pytest

from zieros_firewall.domain.analysis.value_objects import SensitiveCategory, SensitiveDataType
from zieros_firewall.infrastructure.detectors.regex_detector import (
    RegexDetector,
    _validate_credit_card,
    _validate_dni,
    _validate_iban_es,
    _validate_nie,
)

ASSET_ID = uuid.uuid4()


@pytest.fixture
def detector() -> RegexDetector:
    return RegexDetector()


class TestDniValidation:
    @pytest.mark.parametrize("dni", ["12345678Z", "00000000T", "99999999R"])
    def test_valid_dnis(self, dni: str) -> None:
        assert _validate_dni(dni) is True

    @pytest.mark.parametrize("dni", ["12345678A", "00000000X", "abcdefghZ"])
    def test_invalid_dnis(self, dni: str) -> None:
        assert _validate_dni(dni) is False


class TestNieValidation:
    @pytest.mark.parametrize("nie", ["X0000000T", "Y0000000Z", "Z0000000M"])
    def test_valid_nies(self, nie: str) -> None:
        assert _validate_nie(nie) is True

    @pytest.mark.parametrize("nie", ["X0000000A", "A1234567B"])
    def test_invalid_nies(self, nie: str) -> None:
        assert _validate_nie(nie) is False


class TestIbanValidation:
    def test_valid_iban(self) -> None:
        assert _validate_iban_es("ES9121000418450200051332") is True

    def test_invalid_iban(self) -> None:
        assert _validate_iban_es("ES0000000000000000000000") is False

    def test_non_spanish_iban(self) -> None:
        assert _validate_iban_es("DE89370400440532013000") is False


class TestCreditCardValidation:
    def test_valid_visa(self) -> None:
        assert _validate_credit_card("4111111111111111") is True

    def test_valid_mastercard(self) -> None:
        assert _validate_credit_card("5500000000000004") is True

    def test_invalid_card(self) -> None:
        assert _validate_credit_card("1234567890123456") is False


class TestRegexDetector:
    def test_detect_dni(self, detector: RegexDetector) -> None:
        findings = detector.detect("12345678Z", "dni", 0, 0, ASSET_ID)
        assert len(findings) == 1
        assert findings[0].data_type == SensitiveDataType.PII_DNI
        assert findings[0].category == SensitiveCategory.PII

    def test_detect_nie(self, detector: RegexDetector) -> None:
        findings = detector.detect("X0000000T", "nie", 0, 0, ASSET_ID)
        assert len(findings) == 1
        assert findings[0].data_type == SensitiveDataType.PII_NIE

    def test_detect_email(self, detector: RegexDetector) -> None:
        findings = detector.detect("usuario@empresa.com", "email", 0, 0, ASSET_ID)
        assert len(findings) == 1
        assert findings[0].data_type == SensitiveDataType.PII_EMAIL
        assert findings[0].confidence.value >= 0.99

    def test_detect_phone(self, detector: RegexDetector) -> None:
        findings = detector.detect("+34 612 345 678", "telefono", 0, 0, ASSET_ID)
        assert len(findings) == 1
        assert findings[0].data_type == SensitiveDataType.PII_PHONE

    def test_detect_iban(self, detector: RegexDetector) -> None:
        findings = detector.detect("ES9121000418450200051332", "cuenta", 0, 0, ASSET_ID)
        assert len(findings) == 1
        assert findings[0].data_type == SensitiveDataType.FINANCIAL_IBAN
        assert findings[0].category == SensitiveCategory.FINANCIAL

    def test_detect_credit_card(self, detector: RegexDetector) -> None:
        findings = detector.detect("4111111111111111", "tarjeta", 0, 0, ASSET_ID)
        assert len(findings) == 1
        assert findings[0].data_type == SensitiveDataType.FINANCIAL_CREDIT_CARD

    def test_detect_password(self, detector: RegexDetector) -> None:
        findings = detector.detect("password: s3cr3t!", "config", 0, 0, ASSET_ID)
        assert len(findings) == 1
        assert findings[0].data_type == SensitiveDataType.SECRET_PASSWORD
        assert findings[0].category == SensitiveCategory.CREDENTIALS

    def test_detect_private_key(self, detector: RegexDetector) -> None:
        findings = detector.detect("-----BEGIN RSA PRIVATE KEY-----", "key", 0, 0, ASSET_ID)
        assert len(findings) == 1
        assert findings[0].data_type == SensitiveDataType.SECRET_PRIVATE_KEY

    def test_detect_nothing_on_empty(self, detector: RegexDetector) -> None:
        assert detector.detect("", "col", 0, 0, ASSET_ID) == []
        assert detector.detect(None, "col", 0, 0, ASSET_ID) == []

    def test_detect_nothing_on_clean_data(self, detector: RegexDetector) -> None:
        assert detector.detect("Hello world", "col", 0, 0, ASSET_ID) == []
        assert detector.detect(42, "col", 0, 0, ASSET_ID) == []

    def test_invalid_dni_not_detected(self, detector: RegexDetector) -> None:
        findings = detector.detect("12345678A", "dni", 0, 0, ASSET_ID)
        assert len(findings) == 0

    def test_detector_id(self, detector: RegexDetector) -> None:
        assert detector.detector_id == "regex_detector"

    def test_lopd_category_set_for_pii(self, detector: RegexDetector) -> None:
        findings = detector.detect("12345678Z", "dni", 0, 0, ASSET_ID)
        assert findings[0].lopd_category is not None
