Build a CRM web app for a small lawn care business, "Chinni Lawn & Sprinkler Services".

STACK
- PostgreSQL; Python FastAPI with SQLAlchemy, Alembic, Pydantic; React (Vite, React Router)
- Folders: /backend and /frontend, plus a README with setup/run steps for both
- Config via .env (DATABASE_URL, SMTP settings, CORS origins) with a .env.example.
  CORS must allow both http://localhost:5173 and http://127.0.0.1:5173.

FRONTEND (clean, professional, responsive, with nav bar)
- Home: hero, short intro, CTA button to Contact
- About: editable placeholder text
- Services: cards for Lawn Mowing, Sprinkler Installation, Landscaping (title, description, icon placeholder)
- Contact: form with Name, Address, Email, Phone, and a multi-line "What service would you like from us?".
  Validate all fields (required, valid email, valid phone).
  On success, replace the form with: "Thank you! Your request for service has been received.
  A representative will reach out to you during business hours."
  On failure, show a friendly error.

DATABASE (Alembic migration creates sequences and tables)
- customer: customer_id (PK, sequence starting at 10000, always 5 digits), customer_name (text),
  customer_details (JSONB: address, email, phone, other info)
- request: request_id (PK, sequence starting at 10000, always 5 digits), customer_id (FK),
  request_details (JSONB: customer snapshot, request text, service activity, notes,
  invoice info, status, timestamps)

BACKEND
- Full CRUD under /api for /customers and /requests (POST, GET list, GET by id, PUT, DELETE),
  with Pydantic models, proper status codes, and 404 handling
- Public POST /api/contact: in ONE transaction, create the customer, create a request with
  status "New", and return both IDs. After that, send a confirmation email in a background
  task (SMTP via env vars, simple HTML template); log email failures without failing the request.
- Add /api/health, type hints, basic error handling, and pytest tests for CRUD and contact.

Work step by step: project structure and DB, then backend, then frontend. Explain how to run each part.