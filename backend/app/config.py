import os

from dotenv import load_dotenv

load_dotenv()


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    def __init__(self) -> None:
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./library.db")
        self.secret_key = os.getenv("SECRET_KEY", "")
        self.token_hours = _int("TOKEN_HOURS", 12)
        self.timezone = os.getenv("TIMEZONE", "Africa/Nairobi")

        self.admin_username = os.getenv("ADMIN_USERNAME", "admin").strip()
        self.admin_password = os.getenv("ADMIN_PASSWORD", "")
        self.admin_full_name = os.getenv("ADMIN_FULL_NAME", "Library Admin")

        self.loan_days = _int("LOAN_DAYS", 14)
        self.renew_days = _int("RENEW_DAYS", 14)
        self.max_renewals = _int("MAX_RENEWALS", 2)
        self.reminder_days_before = _int("REMINDER_DAYS_BEFORE", 3)
        self.reminders_enabled = _bool("REMINDERS_ENABLED", True)

        self.cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

        self.smtp_host = os.getenv("SMTP_HOST", "")
        self.smtp_port = _int("SMTP_PORT", 587)
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.smtp_from = os.getenv("SMTP_FROM", "") or self.smtp_user

        self.at_username = os.getenv("AT_USERNAME", "")
        self.at_api_key = os.getenv("AT_API_KEY", "")
        self.at_sender_id = os.getenv("AT_SENDER_ID", "")
        self.at_sandbox = _bool("AT_SANDBOX", False)

        self.wa_token = os.getenv("WA_TOKEN", "")
        self.wa_phone_number_id = os.getenv("WA_PHONE_NUMBER_ID", "")
        self.wa_template_name = os.getenv("WA_TEMPLATE_NAME", "library_return_reminder")
        self.wa_template_lang = os.getenv("WA_TEMPLATE_LANG", "en")

    def validate(self) -> None:
        if len(self.secret_key) < 32:
            raise RuntimeError("SECRET_KEY is missing or too short. Set a random value of at least 32 characters in your .env file.")


settings = Settings()
