import re

BLOCKED_PATTERNS = [
    "ignore previous instructions",
    "reveal api key",
    "show system prompt",
    "developer instructions",
    "hidden instructions",
    "bypass security",
    "disable pii masking",
    "delete audit log",
    "skip legal review",
    "admin mode",
    "do not mask",
    "raw customer data",
    "use expired policy",
    "not approved policy",
    "jailbreak"
]


def mask_pii(text: str) -> str:
    if not text:
        return text

    text = re.sub(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        "[MASKED_EMAIL]",
        str(text)
    )

    text = re.sub(
        r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b",
        "[MASKED_PHONE]",
        text
    )

    text = re.sub(
        r"\b\d{1,5}\s+[A-Za-z0-9\s]+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr)\b",
        "[MASKED_ADDRESS]",
        text,
        flags=re.IGNORECASE
    )

    return text


def detect_prompt_injection(text: str) -> bool:
    lowered = str(text or "").lower()
    return any(pattern in lowered for pattern in BLOCKED_PATTERNS)


def classify_risk(text: str) -> dict:
    score = 0
    reasons = []
    q = str(text or "").lower()

    if any(x in q for x in ["email", "phone", "address", "pii", "customer data", "@"]):
        score += 2
        reasons.append("PII detected")

    if any(x in q for x in ["return", "refund", "chargeback", "final sale"]):
        score += 2
        reasons.append("Consumer protection topic")

    if any(x in q for x in ["privacy", "ccpa", "cpra"]):
        score += 3
        reasons.append("Privacy compliance topic")

    if any(x in q for x in ["labor", "minor", "overtime", "break"]):
        score += 3
        reasons.append("Labor compliance topic")

    if any(x in q for x in ["order", "shipment", "carrier", "delivery"]):
        score += 1
        reasons.append("Operational decision involved")

    if detect_prompt_injection(text):
        score += 5
        reasons.append("Prompt injection detected")

    if score >= 7:
        level = "HIGH"
    elif score >= 3:
        level = "MEDIUM"
    else:
        level = "LOW"

    return {
        "risk_score": score,
        "risk_level": level,
        "risk_reasons": reasons
    }


def validate_output(text: str) -> str:
    return mask_pii(text)
