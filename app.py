from __future__ import annotations

import logging
from datetime import datetime
from html import escape

import streamlit as st

try:
    from streamlit_autorefresh import st_autorefresh
except Exception:  # pragma: no cover - optional dependency
    st_autorefresh = None

from email_automation.models import EmailCampaign, SMTPSettings
from email_automation.services.scheduler import scheduler
from email_automation.validators import (
    parse_recipient_list,
    validate_non_empty,
    validate_sender_email,
)


st.set_page_config(
    page_title="MailAnfal",
    page_icon="✉️",
    layout="wide",
    initial_sidebar_state="expanded",
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("mailanfal.app")


DEFAULT_TITLE = "Weekly Team Update"
DEFAULT_SUBJECT = "Weekly Team Update | Action Items and Highlights"
DEFAULT_BODY = (
    "Hello team,\n\n"
    "Here is a clean professional update with the main highlights, priorities, and next steps.\n\n"
    "Best regards,\n"
    "Your Name"
)
DEFAULT_RECIPIENTS = "person1@example.com\nperson2@example.com"
AUTO_REFRESH_MS = 2000


def init_state() -> None:
    defaults = {
        "campaign_title": DEFAULT_TITLE,
        "campaign_subject": DEFAULT_SUBJECT,
        "campaign_body": DEFAULT_BODY,
        "campaign_recipients": DEFAULT_RECIPIENTS,
        "scheduled_for": datetime.now().replace(second=0, microsecond=0),
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
            :root {
                --bg-start: #f3f8ff;
                --bg-end: #e2efff;
                --primary: #1d4ed8;
                --primary-strong: #2563eb;
                --primary-soft: #dbeafe;
                --ink: #0f172a;
                --muted: #4b6b9a;
                --card: rgba(255, 255, 255, 0.82);
                --stroke: rgba(37, 99, 235, 0.14);
            }
            .stApp {
                background:
                    radial-gradient(circle at top left, rgba(96, 165, 250, 0.26), transparent 24%),
                    radial-gradient(circle at top right, rgba(59, 130, 246, 0.18), transparent 22%),
                    linear-gradient(180deg, var(--bg-start) 0%, var(--bg-end) 100%);
                color: var(--ink);
            }
            .block-container {
                padding-top: 2rem;
                padding-bottom: 2rem;
                max-width: 1360px;
            }
            .hero-card {
                border-radius: 30px;
                padding: 30px 32px;
                background: linear-gradient(135deg, #0f4c9c 0%, #1d4ed8 45%, #38bdf8 100%);
                color: white;
                box-shadow: 0 28px 76px rgba(29, 78, 216, 0.24);
                border: 1px solid rgba(255, 255, 255, 0.08);
            }
            .hero-kicker {
                text-transform: uppercase;
                letter-spacing: 0.18em;
                font-size: 0.72rem;
                opacity: 0.76;
                margin-bottom: 0.7rem;
            }
            .hero-title {
                font-size: 2.85rem;
                line-height: 1.02;
                margin: 0;
                font-weight: 850;
            }
            .hero-subtitle {
                font-size: 1.02rem;
                line-height: 1.65;
                max-width: 920px;
                margin-top: 0.95rem;
                color: rgba(255, 255, 255, 0.9);
            }
            .metric-card {
                background: linear-gradient(180deg, rgba(255,255,255,0.98), rgba(235,243,255,0.88));
                border: 1px solid var(--stroke);
                border-radius: 18px;
                padding: 18px 20px;
                box-shadow: 0 10px 28px rgba(29, 78, 216, 0.08);
            }
            .metric-label {
                font-size: 0.76rem;
                text-transform: uppercase;
                letter-spacing: 0.12em;
                color: var(--primary);
                margin-bottom: 0.35rem;
            }
            .metric-value {
                font-size: 1.5rem;
                font-weight: 800;
                color: #0f2f6a;
            }
            .surface-card {
                background: var(--card);
                border: 1px solid var(--stroke);
                border-radius: 24px;
                padding: 24px;
                box-shadow: 0 20px 48px rgba(29, 78, 216, 0.08);
                backdrop-filter: blur(12px);
            }
            .section-title {
                font-size: 1.15rem;
                font-weight: 800;
                color: #0f2f6a;
                margin-bottom: 0.75rem;
            }
            .section-subtitle {
                color: var(--muted);
                margin-bottom: 1rem;
                line-height: 1.6;
            }
            .status-pill {
                display: inline-flex;
                align-items: center;
                gap: 0.45rem;
                border-radius: 999px;
                padding: 0.4rem 0.75rem;
                font-size: 0.8rem;
                font-weight: 700;
                background: #eff6ff;
                color: #1d4ed8;
                border: 1px solid rgba(37, 99, 235, 0.14);
            }
            section[data-testid="stSidebar"] {
                background: linear-gradient(180deg, #eff6ff 0%, #dbeafe 100%);
                border-right: 1px solid rgba(59,130,246,0.14);
            }
            section[data-testid="stSidebar"] * {
                color: #0f2f6a;
            }
            section[data-testid="stSidebar"] input,
            section[data-testid="stSidebar"] textarea,
            section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
            section[data-testid="stSidebar"] div[data-baseweb="input"] > div {
                background-color: rgba(255, 255, 255, 0.94) !important;
                border: 1px solid rgba(59, 130, 246, 0.18) !important;
                color: #0f172a !important;
            }
            section[data-testid="stSidebar"] label,
            section[data-testid="stSidebar"] p,
            section[data-testid="stSidebar"] span {
                color: #0f2f6a !important;
            }
            .stButton button {
                border-radius: 999px;
                padding: 0.75rem 1.25rem;
                font-weight: 700;
                border: none;
                background: linear-gradient(135deg, #2563eb 0%, #38bdf8 100%);
                color: white;
                box-shadow: 0 18px 36px rgba(37, 99, 235, 0.25);
            }
            .stButton button:hover {
                transform: translateY(-1px);
                box-shadow: 0 22px 42px rgba(37, 99, 235, 0.32);
            }
            .stAlert {
                border-radius: 18px;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def read_uploaded_recipients(uploaded_file) -> str:
    if uploaded_file is None:
        return ""
    raw_bytes = uploaded_file.getvalue()
    return raw_bytes.decode("utf-8", errors="ignore").strip()


def format_send_time(send_at: datetime) -> str:
    return send_at.strftime("%Y-%m-%d %H:%M")


def job_metrics() -> tuple[int, int, int, int]:
    jobs = scheduler.list_jobs()
    queued = sum(job.status == "queued" for job in jobs)
    running = sum(job.status == "running" for job in jobs)
    sent = sum(job.status in {"completed", "completed_with_warnings"} for job in jobs)
    failed = sum(job.status == "failed" for job in jobs)
    return queued, running, sent, failed


def should_autorefresh() -> bool:
    return bool(scheduler.list_jobs())


def maybe_autorefresh() -> None:
    if callable(st_autorefresh) and should_autorefresh():
        st_autorefresh(interval=AUTO_REFRESH_MS, key="mailanfal_auto_refresh")


def render_metrics() -> None:
    queued, running, sent, failed = job_metrics()
    cols = st.columns(4)
    items = [
        ("Queued", queued),
        ("Running", running),
        ("Delivered", sent),
        ("Failed", failed),
    ]
    for col, (label, value) in zip(cols, items):
        with col:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_recipient_summary(recipients: list[str]) -> None:
    count = len(recipients)
    st.markdown(
        f'<div class="status-pill">Recipients ready: {count}</div>',
        unsafe_allow_html=True,
    )


def render_history_section() -> None:
    st.markdown("<div class='section-title'>Campaign History</div>", unsafe_allow_html=True)
    st.caption("Newest jobs appear first. The status table updates automatically while any campaign history exists.")

    jobs = scheduler.list_jobs()
    rows = []
    for job in jobs:
        rows.append(
            {
                "Job ID": job.job_id,
                "Title": job.campaign.title,
                "Status": job.status,
                "Recipients": len(job.campaign.recipients),
                "Send At": format_send_time(job.campaign.scheduled_for),
                "Delivered": len(job.report.delivered) if job.report else 0,
                "Failed": len(job.report.failed) if job.report else 0,
                "Error": job.error,
            }
        )

    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.info("No campaign history yet. Schedule a message to populate this section.")


def build_campaign(
    sender_email: str,
    app_password: str,
    smtp_host: str,
    smtp_port: int,
    use_tls: bool,
    title: str,
    subject: str,
    body: str,
    recipients_input: str,
    send_at: datetime,
) -> tuple[EmailCampaign, SMTPSettings]:
    sender = validate_sender_email(sender_email)
    password = validate_non_empty("App password", app_password)
    campaign_title = validate_non_empty("Message title", title)
    campaign_subject = validate_non_empty("Subject", subject)
    campaign_body = validate_non_empty("Message body", body)
    recipients = parse_recipient_list(recipients_input)

    scheduled_for = send_at if isinstance(send_at, datetime) else datetime.now()
    if scheduled_for < datetime.now():
        scheduled_for = datetime.now()

    campaign = EmailCampaign(
        title=campaign_title,
        subject=campaign_subject,
        body=campaign_body,
        recipients=recipients,
        scheduled_for=scheduled_for,
    )
    smtp = SMTPSettings(
        sender_email=sender,
        password=password,
        host=smtp_host.strip() or "smtp.gmail.com",
        port=int(smtp_port),
        use_tls=use_tls,
    )
    return campaign, smtp


def show_error(message: str, exc: Exception | None = None) -> None:
    if exc is not None:
        logger.exception(message)
    st.error(message)


def main() -> None:
    init_state()
    inject_styles()
    maybe_autorefresh()

    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-kicker">MailAnfal</div>
            <h1 class="hero-title">MailAnfal</h1>
            <div class="hero-subtitle">
                Build polished email campaigns, validate recipients, and schedule delivery from a modern Streamlit dashboard.
                Each recipient receives a personal delivery, and the app tracks job state automatically as campaigns move forward.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    render_metrics()

    st.write("")
    left, right = st.columns([1.25, 0.75], gap="large")

    uploaded_contacts = st.file_uploader(
        "Import recipients from TXT or CSV",
        type=["txt", "csv"],
        help="Optional. Add one email per line or a comma-separated list.",
    )
    imported_recipients = read_uploaded_recipients(uploaded_contacts)

    with st.sidebar:
        st.markdown("### Delivery Settings")
        st.caption("Blue theme, clean delivery, and secure SMTP scheduling.")
        sender_email = st.text_input("Sender email", placeholder="you@example.com")
        app_password = st.text_input("App password", type="password", placeholder="Enter your app password")
        smtp_host = st.text_input("SMTP host", value="smtp.gmail.com")
        smtp_port = st.number_input("SMTP port", min_value=1, max_value=65535, value=587, step=1)
        use_tls = st.checkbox("Use TLS", value=True)
        st.caption("Use your email provider's app password, not your normal login password.")

    with left:
        st.markdown("<div class='section-title'>Campaign Composer</div>", unsafe_allow_html=True)
        st.markdown(
            "<div class='section-subtitle'>Write the title, subject, and message once, then schedule delivery to every recipient in the list.</div>",
            unsafe_allow_html=True,
        )
        with st.form("campaign_form", border=False):
            title = st.text_input("Message title", value=st.session_state.campaign_title)
            subject = st.text_input("Subject", value=st.session_state.campaign_subject)
            recipients_input = st.text_area(
                "Recipient list",
                value=imported_recipients or st.session_state.campaign_recipients,
                height=150,
                placeholder="person1@example.com\nperson2@example.com",
                help="Separate emails with a new line, comma, or semicolon.",
            )
            body = st.text_area(
                "Message body",
                value=st.session_state.campaign_body,
                height=250,
                help="Write the email body in a clear, professional format.",
            )
            send_at = st.datetime_input(
                "Schedule send time",
                value=st.session_state.scheduled_for,
                help="Default is now. If the selected time is in the past, the email sends immediately.",
            )

            submitted = st.form_submit_button("Schedule campaign")

        if submitted:
            try:
                campaign, smtp = build_campaign(
                    sender_email=sender_email,
                    app_password=app_password,
                    smtp_host=smtp_host,
                    smtp_port=int(smtp_port),
                    use_tls=use_tls,
                    title=title,
                    subject=subject,
                    body=body,
                    recipients_input=recipients_input,
                    send_at=send_at,
                )

                st.session_state.campaign_title = campaign.title
                st.session_state.campaign_subject = campaign.subject
                st.session_state.campaign_body = campaign.body
                st.session_state.campaign_recipients = recipients_input.strip()
                st.session_state.scheduled_for = campaign.scheduled_for

                job_id = scheduler.schedule(campaign, smtp)
                st.success(
                    f"Campaign scheduled successfully. Job ID: {job_id}. It will send at {format_send_time(campaign.scheduled_for)}."
                )
                st.info(
                    f"Recipients: {len(campaign.recipients)} | Delivery mode: individual sends | Status updates refresh automatically."
                )
            except ValueError as exc:
                show_error(str(exc), exc)
            except Exception as exc:
                show_error("Unable to schedule the campaign right now. Please review the inputs and try again.", exc)

    with right:
        st.markdown("<div class='section-title'>Delivery Notes</div>", unsafe_allow_html=True)
        st.markdown(
            """
            <div class="surface-card">
                <div class="section-subtitle" style="margin-bottom:0;">
                    The app validates sender, recipients, and schedule time before enqueuing a campaign.
                    Active jobs refresh automatically, and recently completed jobs continue refreshing briefly so success states are visible.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        render_recipient_summary(parse_recipient_list(st.session_state.campaign_recipients))
        st.caption("Status is updated in the history section below as jobs move from queued to running and completed.")

    st.write("")
    st.divider()
    render_history_section()


if __name__ == "__main__":
    main()



