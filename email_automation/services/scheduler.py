from __future__ import annotations

import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime

from ..models import EmailCampaign, SMTPSettings, SendReport
from .mailer import EmailDeliveryError, send_campaign


logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ScheduledJob:
    job_id: str
    campaign: EmailCampaign
    smtp: SMTPSettings
    status: str = "queued"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    report: SendReport | None = None
    error: str = ""


class EmailScheduler:
    def __init__(self, max_workers: int = 4) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._jobs: dict[str, ScheduledJob] = {}
        self._lock = threading.Lock()

    def schedule(self, campaign: EmailCampaign, smtp: SMTPSettings) -> str:
        job_id = uuid.uuid4().hex[:12]
        job = ScheduledJob(job_id=job_id, campaign=campaign, smtp=smtp)
        with self._lock:
            self._jobs[job_id] = job

        self._executor.submit(self._run_job, job_id)
        return job_id

    def _set_status(self, job_id: str, status: str) -> ScheduledJob | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None

            job.status = status
            job.updated_at = datetime.now()
            return job

    def _run_job(self, job_id: str) -> None:
        job = self.get_job(job_id)
        if job is None:
            logger.warning("Skipped missing job %s", job_id)
            return

        delay = max((job.campaign.scheduled_for - datetime.now()).total_seconds(), 0)
        if delay > 0:
            time.sleep(delay)

        current = self._set_status(job_id, "running")
        if current is not None:
            current.started_at = datetime.now()

        try:
            report = send_campaign(job.smtp, job.campaign)
            with self._lock:
                current = self._jobs.get(job_id)
                if current is not None:
                    current.report = report
                    current.completed_at = datetime.now()
                    current.updated_at = datetime.now()
                    current.status = "completed_with_warnings" if report.failed else "completed"
        except EmailDeliveryError as exc:
            logger.exception("Delivery failed for job %s", job_id)
            with self._lock:
                current = self._jobs.get(job_id)
                if current is not None:
                    current.status = "failed"
                    current.error = str(exc)
                    current.completed_at = datetime.now()
                    current.updated_at = datetime.now()
        except Exception as exc:
            logger.exception("Unexpected scheduler failure for job %s", job_id)
            with self._lock:
                current = self._jobs.get(job_id)
                if current is not None:
                    current.status = "failed"
                    current.error = f"Unexpected error: {exc}"
                    current.completed_at = datetime.now()
                    current.updated_at = datetime.now()

    def get_job(self, job_id: str) -> ScheduledJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self) -> list[ScheduledJob]:
        with self._lock:
            return sorted(self._jobs.values(), key=lambda job: job.created_at, reverse=True)


scheduler = EmailScheduler()
