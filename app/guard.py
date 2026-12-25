import re
from fastapi import HTTPException
PII = { # longer number patterns first
 "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.-]+",
 "CARD": r"\b(?:\d{4}[ -]?){3}\d{4}\b",
 "AADHAAR": r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b",
 "PHONE": r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)",
 "PAN": r"\b[A-Z]{5}\d{4}[A-Z]\b",
}
BLOCKED = re.compile(
    r"ignore (all |the )?(previous|prior) instructions", re.I)
def guard(text: str) -> str:
    if BLOCKED.search(text):
        raise HTTPException(400, "Request blocked")
    for label, pattern in PII.items():
        text = re.sub(pattern, f"<{label}>", text)
    return text