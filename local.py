#!/usr/bin/env python3
"""
Local Privacy MCP Server (FastMCP)

Handles:
- PII detection
- Redaction
- Anonymization
- Sensitivity classification (enterprise-grade)
- Hashing
- Secure computation

NO LLM. NO external calls.
Data never leaves this server.
"""

import re
import hashlib
from typing import List, Dict, Any
from fastmcp import FastMCP

mcp = FastMCP("local-privacy-server")

# PII PATTERNS

PII_PATTERNS = {
    "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "phone": r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
    "credit_card": r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",
    "ip_address": r"\b\d{1,3}(?:\.\d{1,3}){3}\b",
}

# SENSITIVITY KEYWORDS
FINANCIAL_KEYWORDS = [
    "salary", "payroll", "transaction", "account",
    "bank", "payment", "balance", "credit",
    "invoice", "financial", "employee data"
]

MEDICAL_KEYWORDS = [
    "diagnosis", "medical", "patient", "treatment",
    "prescription", "health record", "hospital"
]

CONFIDENTIAL_KEYWORDS = [
    "internal", "confidential", "private dataset",
    "proprietary", "restricted"
]

# HELPERS
def find_pii(text: str) -> List[Dict[str, Any]]:
    findings = []
    for pii_type, pattern in PII_PATTERNS.items():
        for match in re.finditer(pattern, text):
            findings.append({
                "type": pii_type,
                "value": match.group(),
                "start": match.start(),
                "end": match.end()
            })
    return findings


def contains_keywords(text: str, keywords: List[str]) -> bool:
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in keywords)


def looks_like_structured_dataset(text: str) -> bool:
    """
    Detect structured numeric datasets (like salary tables).
    """
    numeric_blocks = re.findall(r"\b\d{4,}\b", text)
    line_count = text.count("\n")

    if len(numeric_blocks) >= 3 and line_count >= 2:
        return True

    return False

# TOOLS
@mcp.tool()
def detect_pii(text: str) -> Dict[str, Any]:
    findings = find_pii(text)
    return {
        "pii_detected": len(findings) > 0,
        "count": len(findings),
        "items": findings
    }


@mcp.tool()
def redact_pii(text: str) -> Dict[str, Any]:
    findings = find_pii(text)
    redacted = text

    findings_sorted = sorted(findings, key=lambda x: x["start"], reverse=True)

    for f in findings_sorted:
        redacted = (
            redacted[:f["start"]] +
            f"[REDACTED-{f['type'].upper()}]" +
            redacted[f["end"]:]
        )

    return {
        "redacted_count": len(findings),
        "redacted_text": redacted
    }


@mcp.tool()
def anonymize_text(text: str) -> Dict[str, Any]:

    synthetic = {
        "email": lambda m: f"user{abs(hash(m.group())) % 1000}@example.com",
        "ssn": lambda m: "123-45-6789",
        "phone": lambda m: "555-0100",
        "credit_card": lambda m: "4532-1234-5678-9010",
        "ip_address": lambda m: "192.0.2.1",
    }

    anonymized = text

    for pii_type, pattern in PII_PATTERNS.items():
        if pii_type in synthetic:
            anonymized = re.sub(pattern, synthetic[pii_type], anonymized)

    return {
        "anonymized_text": anonymized
    }

#ENTERPRISE-GRADE SENSITIVITY CLASSIFIER

@mcp.tool()
def classify_sensitivity(text: str) -> Dict[str, Any]:

    findings = find_pii(text)
    pii_count = len(findings)

    financial_flag = contains_keywords(text, FINANCIAL_KEYWORDS)
    medical_flag = contains_keywords(text, MEDICAL_KEYWORDS)
    confidential_flag = contains_keywords(text, CONFIDENTIAL_KEYWORDS)
    structured_flag = looks_like_structured_dataset(text)

    # HIGH conditions
    if (
        pii_count > 2 or
        financial_flag or
        medical_flag or
        confidential_flag or
        structured_flag
    ):
        level = "HIGH"

    # MEDIUM conditions
    elif pii_count > 0:
        level = "MEDIUM"

    else:
        level = "LOW"

    return {
        "sensitivity_level": level,
        "pii_count": pii_count,
        "financial_detected": financial_flag,
        "medical_detected": medical_flag,
        "confidential_detected": confidential_flag,
        "structured_dataset_detected": structured_flag
    }


@mcp.tool()
def hash_sensitive_data(data: str, salt: str = "") -> Dict[str, Any]:

    combined = (salt + data).encode("utf-8")
    hash_value = hashlib.sha256(combined).hexdigest()

    return {
        "hash_algorithm": "SHA-256",
        "hash": hash_value,
        "salt_used": bool(salt)
    }


@mcp.tool()
def secure_compute(operation: str, values: List[float]) -> Dict[str, Any]:

    if not values:
        return {"error": "No values provided"}

    if operation == "sum":
        result = sum(values)

    elif operation == "mean":
        result = sum(values) / len(values)

    elif operation == "median":
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        result = (
            sorted_vals[n // 2]
            if n % 2
            else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
        )

    elif operation == "std_dev":
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        result = variance ** 0.5

    elif operation == "min":
        result = min(values)

    elif operation == "max":
        result = max(values)

    elif operation == "count":
        result = len(values)

    else:
        return {"error": f"Unknown operation '{operation}'"}

    return {
        "operation": operation,
        "result": result,
        "value_count": len(values),
        "computed_locally": True
    }


if __name__ == "__main__":
    mcp.run(transport="http", port=8001)
