from __future__ import annotations

import re
from email.utils import parseaddr

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def normalize_recipient_block(raw_text: str) -> str:
    return "\n".join(line.strip() for line in raw_text.splitlines()).strip()


def parse_recipient_list(raw_text: str) -> list[str]:
    if not raw_text or not raw_text.strip():
        raise ValueError("Add at least one recipient email.")

    candidates = re.split(r"[\n,;]+", raw_text)
    recipients: list[str] = []
    seen: set[str] = set()
    invalid: list[str] = []

    for candidate in candidates:
        email = parseaddr(candidate.strip())[1] or candidate.strip()
        if not email:
            continue

        if not EMAIL_PATTERN.match(email):
            invalid.append(candidate.strip())
            continue

        normalized = email.lower()
        if normalized not in seen:
            seen.add(normalized)
            recipients.append(email)

    if invalid:
        raise ValueError(
            "These recipient addresses are invalid: " + ", ".join(invalid)
        )

    if not recipients:
        raise ValueError("Add at least one valid recipient email.")

    return recipients


def validate_sender_email(sender_email: str) -> str:
    email = parseaddr(sender_email.strip())[1] or sender_email.strip()
    if not EMAIL_PATTERN.match(email):
        raise ValueError("Enter a valid sender email address.")
    return email


def validate_non_empty(field_name: str, value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty.")
    return cleaned
