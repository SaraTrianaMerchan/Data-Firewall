from __future__ import annotations

from enum import Enum

from zieros_firewall.domain.shared.value_object import ValueObject


class SensitiveDataType(str, Enum):
    PII_DNI = "PII_DNI"
    PII_NIE = "PII_NIE"
    PII_PASSPORT = "PII_PASSPORT"
    PII_EMAIL = "PII_EMAIL"
    PII_PHONE = "PII_PHONE"
    PII_ADDRESS = "PII_ADDRESS"
    PII_NAME = "PII_NAME"
    PII_DOB = "PII_DOB"
    FINANCIAL_IBAN = "FINANCIAL_IBAN"
    FINANCIAL_CREDIT_CARD = "FINANCIAL_CREDIT_CARD"
    FINANCIAL_AMOUNT = "FINANCIAL_AMOUNT"
    SECRET_API_KEY = "SECRET_API_KEY"
    SECRET_TOKEN = "SECRET_TOKEN"
    SECRET_PASSWORD = "SECRET_PASSWORD"
    SECRET_PRIVATE_KEY = "SECRET_PRIVATE_KEY"
    BUSINESS_CONTRACT = "BUSINESS_CONTRACT"
    BUSINESS_IP = "BUSINESS_IP"


class SensitiveCategory(str, Enum):
    PII = "PII"
    FINANCIAL = "FINANCIAL"
    CREDENTIALS = "CREDENTIALS"
    BUSINESS_SECRET = "BUSINESS_SECRET"
    SPECIAL_CATEGORY = "SPECIAL_CATEGORY"


class LOPDCategory(str, Enum):
    BASIC_PII = "BASIC_PII"
    SPECIAL_CATEGORY = "SPECIAL_CATEGORY"
    CRIMINAL = "CRIMINAL"
    MINOR = "MINOR"


class SensitivityLevel(str, Enum):
    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    RESTRICTED = "RESTRICTED"
    TOP_SECRET = "TOP_SECRET"


class BusinessCategory(str, Enum):
    CUSTOMERS = "CUSTOMERS"
    EMPLOYEES = "EMPLOYEES"
    SUPPLIERS = "SUPPLIERS"
    FINANCIAL = "FINANCIAL"
    CONTRACTS = "CONTRACTS"
    HR = "HR"
    PRODUCTS = "PRODUCTS"
    OPERATIONS = "OPERATIONS"
    INTELLECTUAL_PROPERTY = "INTELLECTUAL_PROPERTY"
    SALES = "SALES"
    PURCHASES = "PURCHASES"


class RegulatoryFlag(str, Enum):
    RGPD = "RGPD"
    LOPD_GDD = "LOPD_GDD"
    AI_ACT = "AI_ACT"
    ISO27001 = "ISO27001"
    NIS2 = "NIS2"
    ENS = "ENS"


class Confidence(ValueObject):
    def __init__(self, value: float) -> None:
        if not 0.0 <= value <= 1.0:
            msg = "Confidence must be between 0.0 and 1.0"
            raise ValueError(msg)
        self.value = value
