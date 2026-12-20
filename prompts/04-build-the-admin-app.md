Build a separate admin web app for the owner of Chinni Lawn & Sprinkler Services.
It reuses the existing PostgreSQL database and FastAPI backend in /backend (tables: customer, request;
JSONB columns customer_details and request_details). Do not change the existing table structure or the
homeowner frontend. Create a new /admin-frontend folder (React, Vite, React Router) on port 5174, and add
http://localhost:5174 to the backend CORS origins in .env and .env.example.
Always use "localhost", not 127.0.0.1, in all URLs, CORS origins, and OAuth settings.

STATUS WORKFLOW
Statuses, in order: requested, contacted, quoted, approved, scheduled, completed, invoiced, paid.
- The public /api/contact endpoint currently sets "New". Change it to "requested" and add an Alembic
  data migration converting existing "New" rows to "requested".
- Every status change appends to a status_history list in request_details (status, timestamp, user email).
- The owner may move a request to any of the 8 statuses (forward or back).

AUTHENTICATION (Google OAuth / OpenID Connect)
- "Sign in with Google" on the frontend. Google client ID (and secret, if needed) come from .env.
- The backend verifies the Google ID token: signature, audience (our client ID), expiry, issuer,
  and email_verified = true. Never trust identity claims sent from the frontend.
- Add an admin_user table (Alembic migration): email (unique), is_active, created_at, last_login_at.
  Only emails in this allowlist may sign in. Anyone else gets 403, and the attempt is logged
  (log the email, never tokens).
- After verification, the backend issues its own short-lived session JWT (secret and expiry in .env,
  stored in an HttpOnly cookie or kept in memory). All admin endpoints require it.
- Lock down the existing /customers and /requests CRUD endpoints so they require this auth.
  /api/contact and /api/health stay public.
- Add a CLI script to add, list, and deactivate allowed admin emails. No default or hardcoded admins.
- Frontend: login page, protected routes, logout, redirect to login on 401.

BACKEND ADDITIONS (under /api/admin, all authenticated)
- GET /requests?tab=ongoing|paid: ongoing = any status except paid; paid = status paid. Newest first,
  with customer name, customer details, and request text.
- PATCH /requests/{request_id}/status: body {status}, validated against the 8 values.
- POST /requests/{request_id}/notes: body {text}; stores {text, timestamp, user} in a notes list in
  request_details. Notes can also be listed, edited, and deleted.
- Add pytest tests for: token verification (mock Google), allowlist rejection (403), missing/invalid
  session (401), tab filtering, status change, and notes.

FRONTEND
- Clean, responsive dashboard with two tabs: "Ongoing Requests" and "Paid Requests", each with a count.
- Each request is a line item showing request ID, customer name, service requested, a color-coded
  status badge, and date received.
- Clicking a line item expands it to show full customer details (address, email, phone), the full request
  text, a status dropdown with the 8 statuses (saves on change, with a success/error message), the status
  history, and a notes section to add, view, edit, and delete notes.
- When a request is moved to paid, it moves to the Paid tab.
- Search by customer name or request ID, plus a status filter on the Ongoing tab.

README additions
- Step-by-step local Google setup: create a Google Cloud project; configure the OAuth consent screen
  (External, Testing mode) and add my account as a test user; create a Web application OAuth client with
  authorized JavaScript origin http://localhost:5174 (and the redirect URI if one is used); where to put
  the client ID/secret in .env.
- How to add the first admin email with the CLI script, and how to run the admin backend and frontend.
- Production notes: HTTPS only, add production URLs in Google Console, publish the consent screen.

Work step by step: backend and migrations, then tests, then frontend. Explain how to run each part.