from __future__ import annotations

from datetime import datetime
from email_automation.models import EmailCampaign, SMTPSettings
from email_automation.services.mailer import send_campaign
from email_automation.validators import (
    parse_recipient_list,
    validate_non_empty,
    validate_sender_email,
)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Email automation CLI")
    parser.add_argument("--sender", required=True, help="Sender email address")
    parser.add_argument("--password", required=True, help="SMTP app password")
    parser.add_argument("--emails", required=True, help="Recipient list")
    parser.add_argument("--subject", required=True, help="Email subject")
    parser.add_argument("--title", default="Automated Message", help="Campaign title")
    parser.add_argument("--message", required=True, help="Message body")
    parser.add_argument("--datetime", required=False, help="Send time YYYY-MM-DD HH:MM")
    parser.add_argument("--smtp-host", default="smtp.gmail.com", help="SMTP host")
    parser.add_argument("--smtp-port", type=int, default=587, help="SMTP port")

    args = parser.parse_args()

    recipients = parse_recipient_list(args.emails)
    sender = validate_sender_email(args.sender)
    subject = validate_non_empty("Subject", args.subject)
    title = validate_non_empty("Title", args.title)
    body = validate_non_empty("Message", args.message)
    scheduled_for = datetime.strptime(args.datetime, "%Y-%m-%d %H:%M") if args.datetime else datetime.now()

    campaign = EmailCampaign(
        title=title,
        subject=subject,
        body=body,
        recipients=recipients,
        scheduled_for=scheduled_for,
    )
    smtp = SMTPSettings(
        sender_email=sender,
        password=args.password,
        host=args.smtp_host,
        port=args.smtp_port,
    )

    report = send_campaign(smtp, campaign)
    print(f"Delivered to {len(report.delivered)} of {report.total_recipients} recipients.")
    if report.failed:
        print("Failures:")
        for recipient, error in report.failed.items():
            print(f"- {recipient}: {error}")


if __name__ == "__main__":
    main()
