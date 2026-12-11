"""Sends the reminder by email, SMS and WhatsApp. Each function returns True only if the provider accepted it."""
import logging
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage

import httpx

from .config import settings
from .messages import EMAIL_SUBJECT, reminder_text
from .utils import pretty_date

log = logging.getLogger("notifications")
TIMEOUT = 15.0


def _mask(value: str) -> str:
    return value[:4] + "****" + value[-3:] if len(value) > 8 else "****"


def email_ready() -> bool:
    return bool(settings.smtp_host and settings.smtp_user and settings.smtp_password and settings.smtp_from)


def sms_ready() -> bool:
    return bool(settings.at_username and settings.at_api_key)


def whatsapp_ready() -> bool:
    return bool(settings.wa_token and settings.wa_phone_number_id)


def send_email(to_email: str, name: str, book: str, due: date) -> bool:
    if not email_ready():
        return False
    msg = EmailMessage()
    msg["Subject"] = EMAIL_SUBJECT
    msg["From"] = settings.smtp_from
    msg["To"] = to_email
    msg.set_content(reminder_text(name, book, due))
    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, 465, timeout=20, context=ssl.create_default_context()) as s:
                s.login(settings.smtp_user, settings.smtp_password)
                s.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as s:
                s.starttls(context=ssl.create_default_context())
                s.login(settings.smtp_user, settings.smtp_password)
                s.send_message(msg)
        return True
    except Exception as exc:  # network, login, rejected address...
        log.error("Reminder email failed: %s", type(exc).__name__)
        return False


def send_sms(phone: str, name: str, book: str, due: date) -> bool:
    """phone looks like +2547XXXXXXXX. Uses Africa's Talking."""
    if not sms_ready():
        return False
    url = ("https://api.sandbox.africastalking.com/version1/messaging" if settings.at_sandbox
           else "https://api.africastalking.com/version1/messaging")
    data = {"username": settings.at_username, "to": phone, "message": reminder_text(name, book, due)}
    if settings.at_sender_id:
        data["from"] = settings.at_sender_id
    try:
        r = httpx.post(url, data=data, headers={"apiKey": settings.at_api_key, "Accept": "application/json"}, timeout=TIMEOUT)
        r.raise_for_status()
        recipients = r.json().get("SMSMessageData", {}).get("Recipients", [])
        ok = bool(recipients) and 100 <= int(recipients[0].get("statusCode", -1)) <= 102
        if not ok:
            log.error("Reminder SMS to %s rejected by provider", _mask(phone))
        return ok
    except Exception as exc:
        log.error("Reminder SMS to %s failed: %s", _mask(phone), type(exc).__name__)
        return False


def send_whatsapp(phone: str, name: str, book: str, due: date) -> bool:
    """Meta WhatsApp Cloud API. A business can only START a chat with an approved template (see README)."""
    if not whatsapp_ready():
        return False
    url = f"https://graph.facebook.com/v21.0/{settings.wa_phone_number_id}/messages"
    body = {
        "messaging_product": "whatsapp",
        "to": phone.lstrip("+"),
        "type": "template",
        "template": {
            "name": settings.wa_template_name,
            "language": {"code": settings.wa_template_lang},
            "components": [{
                "type": "body",
                "parameters": [
                    {"type": "text", "text": name},
                    {"type": "text", "text": book},
                    {"type": "text", "text": pretty_date(due)},
                ],
            }],
        },
    }
    try:
        r = httpx.post(url, json=body, headers={"Authorization": f"Bearer {settings.wa_token}"}, timeout=TIMEOUT)
        r.raise_for_status()
        return True
    except Exception as exc:
        log.error("Reminder WhatsApp to %s failed: %s", _mask(phone), type(exc).__name__)
        return False
