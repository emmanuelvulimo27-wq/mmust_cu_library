# MMUST CU Library

Library system for MMUST Christian Union. Python (FastAPI) backend, React frontend.

* **Librarians** issue books (filling in the borrower's details), upload the library's books, see who has borrowed what, mark books returned and renew them.
* **Admin** sees the totals (borrowed, remaining, returned, overdue), the full list of borrowers with return status, and manages librarians.
* The system sets the borrow date/time and the return date itself (default 14 days).
* A person who has not returned their previous book cannot borrow another (checked by phone number and by email).
* 3 days before the return date, the borrower gets the reminder by **email, SMS and WhatsApp**.

## 1. Run it on your computer

You need Python 3.11+ and Node.js 18+.

**Backend** (open a terminal in the `backend` folder)

    python -m venv venv
    venv\Scripts\activate            (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    copy .env.example .env           (Mac/Linux: cp .env.example .env)

Open `.env` and fill in `SECRET_KEY` (a long random text, instructions are inside the file) and `ADMIN_PASSWORD`. Then:

    uvicorn app.main:app --reload --port 8000

The first admin account is created automatically (username `admin` unless you changed `ADMIN_USERNAME`).

**Frontend** (second terminal, in the `frontend` folder)

    npm install
    npm run dev

Open http://localhost:5173 and sign in as the admin. Create librarian accounts from the **Librarians** page.

## 2. Put it online (one server)

    cd frontend
    npm install
    npm run build
    cd ../backend
    uvicorn app.main:app --host 0.0.0.0 --port 8000

After `npm run build`, the Python program also serves the website, so one server is enough. Use **one worker only** (the reminder timer runs inside the program). Put it behind HTTPS (Render, Railway, a VPS with Caddy/Nginx...). On hosts that wipe files, set `DATABASE_URL` to a PostgreSQL database (add `psycopg2-binary` to requirements.txt); otherwise `library.db` is lost on every redeploy. Back up the database regularly.

## 3. Logo, colours and background

* **Logo:** save the real MMUST CU logo as `frontend/public/logo.png` (square works best). Until then a placeholder emblem is shown.
* **Colours:** edit the first lines of `frontend/src/styles.css` (`--brand` and `--accent`). The ones in the file are placeholders, set them to the official colours.
* **Background:** save a picture as `frontend/public/background.jpg`. Without it you get a soft blue and gold background with a faint cross pattern.
* **Welcome message:** `frontend/src/components/Marquee.jsx`.

## 4. Turning on the reminders

The reminder wording is in `backend/app/messages.py`. The **Dashboard** shows which channels are ready. Reminders go out automatically at 08:00 (retries at 12:00 and 16:00 for any that failed) and also when the server starts. Nobody is reminded twice for the same return date; renewing a book gives a fresh reminder.

**Email:** fill `SMTP_*` in `.env`. For Gmail, turn on 2-step verification and create an *App password*.

**SMS:** create an Africa's Talking account, add airtime, fill `AT_USERNAME` and `AT_API_KEY` (use `AT_SANDBOX=true` and username `sandbox` for testing).

**WhatsApp:** uses Meta's WhatsApp Cloud API. WhatsApp only lets a business start a chat using a pre-approved *message template*:

1. Create a Meta developer app, add WhatsApp, and note the **Phone number ID** and a permanent **access token** (`WA_PHONE_NUMBER_ID`, `WA_TOKEN`).
2. In WhatsApp Manager > Message templates, create a *Utility* template named `library_return_reminder`, language English, with this body:

        Hello {{1}}, praise God! You're reminded to return the book "{{2}}" you borrowed from MMUST CU Library. Please consider returning the book on {{3}}. You can also renew the book if you're interested in continuing to read it. Be blessed. Regards, Bible Study Committee

3. Wait for approval. Until then, email and SMS still work.

## 5. Day-to-day use

* **Borrow a Book:** fill the borrower's two names, phone, email and pick the book. The receipt shows the return date.
* **Borrowers List:** everyone who borrowed, with days remaining and Returned / Not returned. Use the buttons to mark a book returned or renew it, search, filter, or download the list.
* **Books:** add books one by one, or upload a CSV (`title, author, category, copies`).
* To renew a book for a borrower, press **Renew** on their row (adds 14 days, up to 2 times; both are settings in `.env`).

## Tests

    cd backend
    python -m unittest discover -s tests -v
