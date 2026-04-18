from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass(slots=True)
class SMTPSettings:
    sender_email: str
    password: str
    host: str = "smtp.gmail.com"
    port: int = 587
    use_tls: bool = True


@dataclass(slots=True)
class EmailCampaign:
    title: str
    subject: str
    body: str
    recipients: list[str]
    scheduled_for: datetime
    created_at: datetime = field(default_factory=datetime.now)


@dataclass(slots=True)
class SendReport:
    total_recipients: int
    delivered: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.now)
    finished_at: Optional[datetime] = None
    note: str = ""
