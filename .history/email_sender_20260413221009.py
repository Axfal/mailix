import argparse
import smtplib
import time
from datetime import datetime
from email.mime.text import MIMEText

def send_emails(sender, password, emails, subject, message):

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(sender, password)

    for email in emails:
        msg = MIMEText(message)
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = email

        try:
            server.sendmail(sender, email, msg.as_string())
            print(f"Email sent to {email}")
        except Exception as e:
            print(f"Failed to send to {email}: {e}")

    server.quit()


def schedule_email(send_time):

    now = datetime.now()
    delay = (send_time - now).total_seconds()

    if delay > 0:
        print(f"Waiting {int(delay)} seconds to send emails...")
        time.sleep(delay)


def main():

    parser = argparse.ArgumentParser(description="Email Automation Tool")

    parser.add_argument("--sender", required=True, help="Sender email")
    parser.add_argument("--password", required=True, help="Email app password")
    parser.add_argument("--emails", required=True, help="Comma separated emails")
    parser.add_argument("--subject", required=True, help="Email subject")
    parser.add_argument("--message", required=True, help="Email message")
    parser.add_argument("--datetime", required=True, help="Send time (YYYY-MM-DD HH:MM)")

    args = parser.parse_args()

    email_list = args.emails.split(",")

    send_time = datetime.strptime(args.datetime, "%Y-%m-%d %H:%M")

    schedule_email(send_time)

    send_emails(
        args.sender,
        args.password,
        email_list,
        args.subject,
        args.message
    )


if __name__ == "__main__":
    main()