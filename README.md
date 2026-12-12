# Ticket Desk

React + Tailwind / FastAPI / MySQL seat reservation system. MySQL is the source of truth for users, shows, bookings, and active reservations. An email OTP is sent only after the password is checked; SMTP must be configured. Checkout reserves seats but does not collect money or simulate a payment.

## Run locally (Windows PowerShell)

Extract to a fresh location; do not overwrite an existing checkout. The archive has no Git history. Preserve and review your original assessment repository separately.

### 1. Prepare MySQL in Workbench

Start MySQL Server and open its local connection in Workbench. Workbench is a graphical client, not the server itself. Run the following in a query tab using an administrative connection. Replace the sample password locally; never commit it or share it.

```sql
CREATE DATABASE IF NOT EXISTS ticket_booking CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'ticket_app'@'127.0.0.1' IDENTIFIED BY 'REPLACE_WITH_YOUR_LOCAL_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE ON ticket_booking.* TO 'ticket_app'@'127.0.0.1';
USE ticket_booking;
```

In the same Workbench session, open `backend/sql/schema.sql`, ensure `ticket_booking` is the selected default schema, and execute the entire file. Refresh Schemas and confirm with `SHOW TABLES;`. The application account does not need schema creation rights.

If upgrading an existing database, use the relevant additive scripts in `backend/sql/` instead of reinitializing it: `upgrade_signup_otp.sql` and `upgrade_show_cancellation.sql`. Select the existing database before running each script.

### 2. Configure backend

From the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Create a private `.env` in the project root; neither `.env` nor `.env.example` is included. Set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, the generated `APP_SECRET`, and your local `FRONTEND_ORIGIN` (normally `http://localhost:5173`). Email setting names: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, and `SMTP_FROM`. Set your SMTP server, username, app credential and authorized sender in the same file. The SMTP service must support STARTTLS. Use an authorized test mailbox; do not copy passwords into chat, frontend files, or Git. For local testing use a trusted environment. A public deployment requires HTTPS, proper secret storage, rate limiting, a managed mail provider, and database access controls; this ZIP is not deployed.

```powershell
.\.venv\Scripts\python.exe -m backend.seed
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Seed once with a new admin email, from a trusted local terminal. Verify connectivity at http://127.0.0.1:8000/api/health. API docs: http://127.0.0.1:8000/docs.

### 3. Run frontend

In a second terminal, from the project root, with compatible Node (e.g. 22.12+):

```powershell
cd frontend
npm ci
npm run dev
```

Open the Local URL (normally http://localhost:5173). Vite proxies `/api` to FastAPI. A deployed build needs that reverse proxy separately. The frontend keeps the session in memory; refreshing the page signs the UI out.

### 4. Verify in Workbench

1. Register a separate customer, sign in using their email OTP, and choose an available seat on a seeded show.
2. Confirm a reservation and check My Bookings. Verify the same booking in Workbench:
   ```sql
   SELECT id, event_id, user_id, seats_json, total_paise, canceled, hidden
   FROM ticket_booking.bookings ORDER BY id DESC LIMIT 5;
   ```
3. In two separate browser profiles, select the same available seat and submit from both. One should succeed; the other should get a conflict and can refresh the seat map.
4. Cancel before the show starts; the booking remains in history and the seat becomes available. Hide only removes the record from the UI and does not release seats.
5. Sign in as admin and verify create/edit/archive and capacity changes. Archive is blocked when active reservations exist.

`python -m pytest -q` runs validation and API tests using a few mocked SQL boundaries. These are not a live MySQL concurrency or SMTP verification. The SQL read/write and real OTP checks are the manual steps above.

## How it works

Browser → FastAPI → MySQL. The reservation service locks the event row, checks the seats, inserts the booking and writes reservations in one transaction. A composite primary key also prevents duplicate active reservations for the same event/seat. Cancellation checks ownership and releases the seats in one transaction. The booking stores the original price in paise. The server recomputes the total and does not trust the browser's price.

## My AI Usage

ChatGPT drafted the code, tests, and setup guide for this archive. The learner must review and verify the code before submission. Retain the actual prompts and genuine test/commit history in the assessment format. Do not claim AI-generated history or test runs as personally performed. Follow the assessment's co-author and disclosure requirements.
