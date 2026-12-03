# TravelMind

TravelMind is a React + TypeScript travel-planning app backed by a FastAPI API. It supports itinerary planning, mapped activities, PDF and calendar exports, provider booking handoffs, route estimates, trip sharing, and an offline itinerary copy.

## Local setup (Windows PowerShell)

Requirements: Python 3.10+, Node.js 20+, and npm. SQLite is the default database; Docker and Redis are not required for local development.

### 1. Configure and run the backend

```powershell
cd C:\TravelMindAI\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend\.env` before sharing or deploying:

- Set a unique `JWT_SECRET_KEY`.
- Configure `FRONTEND_BASE_URL` and SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM_EMAIL`, and credentials if required) to deliver verification and password-reset links. Without SMTP, local development and tests return a temporary action link in the response; those links are never returned outside development/testing. Keep SMTP credentials only in `backend\.env`.
- Set `AI_PROVIDER` and the matching AI API key if you want live AI itinerary generation. Without a key, the app uses its fallback itinerary generator.
- `DATABASE_URL` defaults to a local SQLite file.
- `OSRM_ROUTING_BASE_URL` defaults to the OSRM public demo service; use a hosted/self-managed endpoint for production.
- For live flight/train status, set `AVIATIONSTACK_API_KEY` and/or `INDIAN_RAIL_API_KEY` in `backend\.env`. These keys stay on the backend; do not put them in the frontend `.env.local`. Aviationstack requires an account plan with HTTPS API access. Indian Rail API is a third-party provider, not an official Indian Railways service.
- For alerts while the app is closed, configure `PUSH_VAPID_PUBLIC_KEY`, `PUSH_VAPID_PRIVATE_KEY`, and `PUSH_VAPID_CLAIM_EMAIL` in `backend\.env`. The browser must use HTTPS or localhost and the user must enable background alerts in the itinerary.

Apply database migrations and start the API:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API is at `http://127.0.0.1:8000`; interactive API docs are at `http://127.0.0.1:8000/docs` in development.

### 2. Configure and run the frontend

Open a second PowerShell terminal:

```powershell
cd C:\TravelMindAI\app
npm.cmd install
Copy-Item .env.example .env.local
npm.cmd run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). `VITE_API_URL` defaults to `http://127.0.0.1:8000/api`; set it in `app\.env.local` only if the API runs elsewhere. Windows PowerShell may block `npm.ps1`, so the commands above use `npm.cmd`.

### 3. Verify

```powershell
cd C:\TravelMindAI\app
npm.cmd run test -- --run
npm.cmd run build
npm.cmd run lint

cd C:\TravelMindAI\backend
.\.venv\Scripts\python.exe -m pytest app\tests -q
```

The frontend build is also the TypeScript check. For offline app-shell testing, first build and then run `npm.cmd run preview`; service workers are intentionally disabled by Vite during development.

## Feature notes

- **Account security:** new accounts must verify their email before signing in. Verification and password-reset links expire after 30 minutes and are single-use. Existing accounts remain verified during migration.
- **Trip budgets:** planning, itinerary, shared-expense, and budget-analysis totals use the destination's local currency (for example INR in India, USD in the United States, EUR in France, and JPY in Japan). Changing a destination converts the current budget using the latest available Frankfurter rate; conversion is approximate and rates can change. If the rate cannot be loaded, the planner shows the destination-currency default and asks you to review it. An unrecognized destination defaults to INR.
- **Booking:** buttons open external provider searches (Google Flights, IRCTC, redBus, Booking.com, Klook). Booking and payment happen on those sites; TravelMind does not confirm reservations.
- **Places:** nearby venue listings come from community-maintained OpenStreetMap tags. Missing hours/fees are shown as not listed; verify with the venue.
- **Routes:** OSRM provides driving distance/time estimates without live traffic. Estimates are not transit or walking directions.
- **Daily budget:** the entered trip budget is split as a planning estimate (25% transport, 30% accommodation, 25% meals, 15% activities, 5% reserve) and allocated across itinerary days; adjust it after checking actual prices.
- **AI usage cost tracking:** Gemini text-token costs use configured standard-tier token rates. These are estimates, not provider invoices, and do not account for free-tier quotas, caching, grounding, taxes, or other provider charges.
- **Itinerary quality:** generation prefers named nearby OpenStreetMap places, rejects common generic/repeated activity and meal templates, and keeps activity-fee estimates within the suggested activity share.
- **Smart calendar:** checks timed activities for overlaps and short inter-place buffers; travel buffers use straight-line estimates, not live routing. Google Calendar gets a trip overview link; import the `.ics` into Google/Outlook for activity events, dated weather heads-ups, and a packing reminder. This is one-way import, not two-way sync.
- **Weather reminders:** dated forecast warnings can be scheduled for 8:00 AM on affected trip days. Notifications require browser permission and TravelMind to remain open in that browser; forecasts cover only the provider's available window.
- **Packing integration:** the itinerary `.ics` includes a preparation event with unchecked packing items from the trip checklist.
- **Flight and train status:** add a flight code or five-digit Indian train number in an itinerary's Travel Tools. Live data requires provider keys in `backend\.env`; a backend monitor refreshes tracked journeys every 15 minutes. Delay alerts start at 15 minutes. Browser push notifications require VAPID keys and user permission; do not enter PNR or passenger details.
- **Offline trips:** after a successful online itinerary load, the app stores a per-user copy on that browser. Users can also create a local-only offline draft with general activity prompts; it does not use AI or verified live venue data and is not uploaded to the account. Copies are cleared on logout; live API features still need connectivity. Use HTTPS or localhost for service-worker support.
- **Trip organizer:** document readiness checklists and emergency contacts are stored only in the current browser and device, and are cleared on logout. The organizer does not store document images, document numbers, or upload contact details.

## Project layout

- `app/` — React/Vite frontend
- `backend/` — FastAPI API, SQLAlchemy models, and Alembic migrations

See [app/README.md](./app/README.md) for frontend-specific commands.
