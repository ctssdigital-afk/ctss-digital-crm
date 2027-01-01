# Chinni Lawn & Sprinkler Services

A small lawn care business website and CRM. The React site collects service requests; the FastAPI backend stores customers and requests in PostgreSQL and can email request confirmations through SMTP.

## The book
This app is the prototype built in my book, "Before the First Developer: A Product Manager's Guide to Building with AI, from Idea to Roadmap." Get it on Amazon: https://www.amazon.com/dp/B0HY5165JM

See the [prompts used to build and run the app](prompts/).

## Project layout

- `backend/` — FastAPI, SQLAlchemy, Alembic migrations, and pytest API tests
- `frontend/` — React, Vite, and React Router

## Requirements

- PostgreSQL 14+ installed and running, with permission to create the `ctss_digital` database
- Python 3.10+ for the FastAPI backend; backend packages are installed from `backend/requirements.txt`
- Node.js 18+ and npm for the React/Vite frontend

## Configuration

From the project root, Copy the example environment file and update it for your machine:

```powershell
Copy-Item .env.example .env
```

Set `DATABASE_URL` to a PostgreSQL connection URL. Set the SMTP values to enable confirmation emails; `CORS_ORIGINS` accepts a comma-separated list (the default allows the Vite development server).

Create the PostgreSQL database before running migrations. For example, from a `psql` prompt:

```sql
CREATE DATABASE ctss_digital;
```

## Run the backend

From the project root:

```powershell
py -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
Set-Location backend
alembic upgrade head
uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`. Run the tests from the `backend` directory with `pytest`.

## Run the frontend

In a second terminal from the project root:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`). The contact form uses `http://localhost:8000/api` by default. To use another API URL, set `VITE_API_BASE_URL` in `frontend\.env.local`, for example:

```dotenv
VITE_API_BASE_URL=http://localhost:8000/api
```

Create a production frontend bundle with `npm run build`.

## Admin dashboard

The owner dashboard is a separate React/Vite app in `admin-frontend/`. It uses the same FastAPI service and PostgreSQL database as the homeowner site; it does not change the homeowner frontend or the existing `customer` and `request` table structures. The admin frontend runs at `http://localhost:5174`.
The admin app uses React Router 7 and requires Node.js 20 or newer.

### Configure Google sign-in

1. In [Google Cloud Console](https://console.cloud.google.com/), create or select a Google Cloud project.
2. Configure the OAuth consent screen for **External** users and set its publishing status to **Testing**. Add the Google account you will use as an admin under **Test users**.
3. Create an OAuth client ID with application type **Web application**.
4. Add `http://localhost:5174` under **Authorized JavaScript origins**. The admin app uses Google Identity Services to return an ID token, so it does not use a redirect flow or require an authorized redirect URI.
5. Copy the client ID into `GOOGLE_CLIENT_ID` in the project-root `.env`. The browser-based ID-token flow does not use a client secret; leave `GOOGLE_CLIENT_SECRET` empty and never put a client secret in frontend code.
6. Set `SESSION_JWT_SECRET` in `.env` to a unique, random secret of at least 32 bytes. For example, in PowerShell:

   ```powershell
   $bytes = New-Object byte[] 48
   $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
   $rng.GetBytes($bytes)
   [Convert]::ToBase64String($bytes)
   ```

   Copy the generated value into `SESSION_JWT_SECRET`. The app uses it to sign short-lived, HTTP-only admin session cookies. Keep it private.

### Run the admin app locally

From the project root, ensure `.env` has the Google client ID and session secret, then apply the migrations and add the first admin email. Run the following from the `backend` directory:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe manage_admins.py add owner@example.com
```

Replace the example email with the exact Google account email you added as a consent-screen test user. The allowlist starts empty; there are no built-in admin accounts. Use `manage_admins.py list` to inspect allowed accounts or `manage_admins.py deactivate owner@example.com` to disable one.

Run the backend from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host localhost --port 8000
```

In another terminal, run the admin frontend:

```powershell
Set-Location admin-frontend
npm install
npm run dev
```

Open `http://localhost:5174`. Existing `CORS_ORIGINS` should include both `http://localhost:5173` (homeowner site) and `http://localhost:5174` (admin dashboard). The admin dashboard redirects to sign-in when its session expires. Customer/request CRUD endpoints require an active admin session; `/api/contact` and `/api/health` remain public.

### Production

Deploy both apps and the API over **HTTPS only**. Set `SESSION_COOKIE_SECURE=true`, use a strong private `SESSION_JWT_SECRET`, and add the production admin frontend origin to `CORS_ORIGINS`. Add the production frontend URL to the Google OAuth client's authorized JavaScript origins in Google Cloud Console. Before opening sign-in to general users, publish the OAuth consent screen instead of leaving it in Testing mode, and review Google's verification requirements for your app.

### Railway

Three services deploy from this repository, each with its own root directory and Dockerfile, plus a Postgres database.

| Service | Root directory | Variables |
| --- | --- | --- |
| API (private) | `backend` | `DATABASE_URL`, `PORT=8000`, `SESSION_JWT_SECRET`, `SESSION_COOKIE_SECURE=true`, `CORS_ORIGINS` (the admin site's URL), `ADMIN_EMAIL`, `GOOGLE_CLIENT_ID`, `SMTP_*` |
| Website | `frontend` | `API_UPSTREAM` (API private host and port) |
| Admin | `admin-frontend` | `API_UPSTREAM` |

Both sites forward API calls over the private network, so the admin session cookie stays on the admin site's own domain. The API runs migrations on every start.

## API overview

- `POST`, `GET`, `PUT`, `DELETE /api/customers` and `/api/customers/{customer_id}`
- `POST`, `GET`, `PUT`, `DELETE /api/requests` and `/api/requests/{request_id}`
- `POST /api/contact` — atomically creates the customer and initial “requested” request, then queues the confirmation email as a background task

Customer and request IDs use PostgreSQL sequences beginning at `10000` and capped at `99999`. Contact requests store a snapshot of the submitted customer details alongside the service request.
