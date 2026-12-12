# Ticket Desk test report

**Run date:** 12 December 2026  
**Source:** Application source from `c22002f`. The later AI disclosure and evidence-link commits did not change application code.

## Automated results

| Check | Result |
| --- | --- |
| Backend: `python -m pytest -ra` | **18 passed**, 1 non-blocking dependency deprecation warning (FastAPI/Starlette TestClient with HTTPX) |
| Frontend: `npm run build` | **Passed**, Vite production build |
| Browser check with test data | Five frontend screens captured; reserved seat disabled, two selected seats total ₹598, and booking history rendered |

The backend suite uses FastAPI's TestClient. It covers password and OTP handling, registration verification, the 24-hour customer session, admin access restrictions, event filters, booking validation and reservation conflict handling, history recovery, and show cancellation and notification retry. Database and email behavior are simulated where the tests use fixtures or mocks.

## Screenshots

The images show the actual React build running locally with fixture API responses. They do not show a deployed website or real account information.

1. [Login](screenshots/01-login.png)
2. [Registration](screenshots/02-registration.png)
3. [Explore shows](screenshots/03-explore.png)
4. [Seat selection](screenshots/04-seat-selection.png)
5. [My Bookings](screenshots/05-my-bookings.png)

## Not verified in this run

Live MySQL persistence, real SMTP delivery, a simultaneous race against a live database, and deployment were not part of this run. A passing test suite does not certify full assessment compliance.
