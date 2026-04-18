# MailAnfal

A modern email automation project with a polished Streamlit UI, reusable mail delivery logic, and background scheduling.

## Features
- Professional Streamlit dashboard
- Secure SMTP login with app password
- Multi-line recipient entry with validation and de-duplication
- Scheduled send time with default set to now
- HTML + plain-text email rendering
- Background scheduler with automatic status refresh
- CLI entry point for direct sending

## Run the app

```bash
pip install -r requirements.txt
streamlit run app.py
```

## CLI usage

```bash
python email_sender.py --sender you@example.com --password APP_PASSWORD --emails "a@x.com,b@y.com" --subject "Hello" --message "Body"
```
