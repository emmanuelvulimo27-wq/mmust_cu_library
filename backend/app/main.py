import logging
from contextlib import asynccontextmanager
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from .config import settings
from .database import Base, SessionLocal, engine
from .models import User
from .reminders import send_due_reminders
from .routers import admin, auth, books, loans
from .security import hash_password

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("library")


def _create_first_admin() -> None:
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.role == "ADMIN").limit(1)) is not None:
            return
        if not settings.admin_password or len(settings.admin_password) < 8:
            raise RuntimeError("Set ADMIN_PASSWORD (at least 8 characters) in your .env file to create the first admin account.")
        db.add(User(
            full_name=settings.admin_full_name, username=settings.admin_username.lower(),
            password_hash=hash_password(settings.admin_password), role="ADMIN",
        ))
        db.commit()
        log.info("First admin account '%s' created.", settings.admin_username)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate()
    Base.metadata.create_all(bind=engine)
    _create_first_admin()

    scheduler = None
    if settings.reminders_enabled:
        # Mornings at 08:00, with two retries later in the day for anything that failed
        scheduler = BackgroundScheduler(timezone=settings.timezone)
        scheduler.add_job(send_due_reminders, "cron", hour="8,12,16", minute=0, id="reminders",
                          max_instances=1, coalesce=True)
        scheduler.start()
        try:
            send_due_reminders()   # catch up if the server was off at 08:00
        except Exception:
            log.exception("Startup reminder run failed")
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


app = FastAPI(title="MMUST CU Library", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(books.router)
app.include_router(loans.router)
app.include_router(admin.router)


@app.get("/api/health")
def health():
    return {"ok": True}


# After `npm run build`, the website is served by this same program (no separate web server needed)
_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.is_dir():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="frontend")
