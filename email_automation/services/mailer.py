from __future__ import annotations

import logging
import socket
import smtplib
import ssl
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

from ..models import EmailCampaign, SMTPSettings, SendReport


logger = logging.getLogger(__name__)


class EmailDeliveryError(RuntimeError):
    pass


def _format_plain_text(campaign: EmailCampaign) -> str:
    return (
        f"{campaign.title}\n\n"
        f"Subject: {campaign.subject}\n\n"
        f"{campaign.body}\n\n"
        f"Scheduled for: {campaign.scheduled_for:%Y-%m-%d %H:%M}"
    )


def _format_html(campaign: EmailCampaign) -> str:

    body_html = "<br>".join(
        escape(line) if line.strip() else "&nbsp;" for line in campaign.body.splitlines()
    )
    return f"""
    <html>
      <body style="margin:0;padding:0;background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#162033;">
        <div style="max-width:720px;margin:0 auto;padding:32px 20px;">
          <div style="background:linear-gradient(145deg,#0f172a 0%,#1e293b 48%,#2563eb 100%);color:#fff;border-radius:24px;padding:28px 30px;box-shadow:0 24px 60px rgba(15,23,42,0.22);">
            <p style="margin:0 0 10px 0;font-size:12px;letter-spacing:0.14em;text-transform:uppercase;opacity:0.75;">Automated Message</p>
            <h1 style="margin:0;font-size:30px;line-height:1.2;">{escape(campaign.title)}</h1>
            <p style="margin:14px 0 0 0;font-size:16px;opacity:0.95;">{escape(campaign.subject)}</p>
          </div>

          <div style="background:#ffffff;border-radius:24px;padding:30px;margin-top:18px;border:1px solid rgba(148,163,184,0.22);box-shadow:0 16px 40px rgba(15,23,42,0.07);">
            <div style="font-size:16px;line-height:1.8;color:#243041;white-space:normal;">{body_html}</div>
            <div style="margin-top:24px;padding-top:18px;border-top:1px solid #e8eef6;color:#5b6678;font-size:13px;">
              Scheduled for {campaign.scheduled_for:%Y-%m-%d %H:%M}
            </div>
          </div>
        </div>
      </body>
    </html>
    """


def _build_message(settings: SMTPSettings, campaign: EmailCampaign, recipient: str) -> MIMEMultipart:
    message = MIMEMultipart("alternative")
    message["Subject"] = campaign.subject
    message["From"] = settings.sender_email
    message["To"] = recipient
    message.attach(MIMEText(_format_plain_text(campaign), "plain", "utf-8"))
    message.attach(MIMEText(_format_html(campaign), "html", "utf-8"))
    return message


def send_campaign(settings: SMTPSettings, campaign: EmailCampaign) -> SendReport:
    report = SendReport(total_recipients=len(campaign.recipients), started_at=datetime.now())
    context = ssl.create_default_context()

    try:
        with smtplib.SMTP(settings.host, settings.port, timeout=30) as server:
            server.ehlo()
            if settings.use_tls:
                server.starttls(context=context)
                server.ehlo()

            server.login(settings.sender_email, settings.password)

            for recipient in campaign.recipients:
                try:
                    server.sendmail(
                        settings.sender_email,
                        recipient,
                        _build_message(settings, campaign, recipient).as_string(),
                    )
                    report.delivered.append(recipient)
                except Exception as exc:
                    logger.exception("Recipient delivery failed for %s", recipient)
                    report.failed[recipient] = f"{type(exc).__name__}: {exc}"

        report.note = (
            "Completed with partial delivery errors."
            if report.failed
            else "All emails were delivered successfully."
        )
        return report
    except smtplib.SMTPAuthenticationError as exc:
        logger.exception("SMTP authentication failed for %s", settings.sender_email)
        raise EmailDeliveryError(
            "Authentication failed. Check the sender address and app password."
        ) from exc
    except (smtplib.SMTPException, OSError, socket.gaierror) as exc:
        logger.exception("Email delivery failed for %s", settings.sender_email)
        raise EmailDeliveryError(f"Email delivery failed: {exc}") from exc
    finally:
        report.finished_at = datetime.now()


