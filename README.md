# DreamSpace Interiors – Service Enquiry & Appointment Booking Management System

A full-stack, database-driven web application built with **Python, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Bootstrap 5**, and **PostgreSQL / SQLite** for **DreamSpace Interiors** (West Bengal, India).

The platform replaces scattered telephone calls, WhatsApp messages, and manual registers with a centralised relational database, customer self-service consultation booking, and a role-protected administrator dashboard.

---

## Key Features

- **Public Studio Website:** Responsive homepage, About Us page, searchable Services catalogue, individual Service Detail pages, and Contact Enquiry form backed by the database.
- **Role-Based Authentication:** Secure registration and login using Werkzeug password hashing and Flask-Login sessions, redirecting customers and administrators to dedicated portals.
- **Customer Portal (`/customer/*`):** Live dashboard overview, service browsing, conflict-checked appointment booking (rejects past dates and double-booked slots), appointment history & cancellation, enquiry tracking with administrator replies, profile updates, and password changes.
- **Administrator Portal (`/admin/*`):** Live database statistics, full Service CRUD (with safe soft-archiving when historical bookings exist), customer directory search (never exposing passwords), enquiry status & response management, and appointment workflow management (`PENDING`, `CONFIRMED`, `REJECTED`, `COMPLETED`, `CANCELLED`).
- **Security Controls:** CSRF protection via Flask-WTF, server-side WTForms validation, ownership verification on every customer record, role-based decorators (`@admin_required`, `@customer_required`), HTTP security headers, `ProxyFix` support for HTTPS reverse proxies, and environment-based secrets.

---

## 1. Prerequisites

- **Python** 3.11 or newer (verified with Python 3.14)
- **pip** and **venv**
- **PostgreSQL** 14+ (for production deployment; local development uses SQLite automatically)
- **Git** (for version control and deployment)

---

## 2. Installation

Clone the repository and create a virtual environment:

```bash
git clone <your-repository-url>
cd dreamspace-interiors
python -m venv venv
```

Activate the virtual environment:

- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## 3. Environment Configuration

Copy `.env.example` to `.env` (never commit `.env` to Git):

```bash
cp .env.example .env
```

Update `.env` with your local or production values:

| Variable | Description | Example |
|---|---|---|
| `FLASK_APP` | Flask entrypoint | `run.py` |
| `FLASK_CONFIG` | Configuration profile (`development`, `testing`, `production`) | `development` |
| `SECRET_KEY` | Strong random secret key for sessions & CSRF | *(generated 32+ char random string)* |
| `DATABASE_URL` | SQLite locally or PostgreSQL URI in production | `sqlite:///dreamspace.db` |
| `SESSION_COOKIE_SECURE` | Set `True` under HTTPS in production | `False` |

---

## 4. Database Initialisation

Apply Alembic migrations and seed the seven core DreamSpace interior design services:

```bash
flask db upgrade
flask init-db
```

Alternatively, run the standalone script:

```bash
python init_db.py
```

*(Note: Seeding creates realistic demonstration service records only—no fake customer bookings are inserted.)*

---

## 5. Creating the Administrator Account

Administrator credentials are **never hardcoded** in source files. Create the initial administrator account securely via the Flask CLI or `init_db.py`:

```bash
flask create-admin
```

Or:

```bash
python init_db.py --create-admin
```

For headless cloud shells (such as Render Shell), you may temporarily export `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_FULL_NAME`, and `ADMIN_PHONE` and run `python init_db.py --create-admin`, then unset the variables immediately afterward.

---

## 6. Running the Application Locally

Start the development server:

```bash
python run.py
```

Open your browser at `http://127.0.0.1:5000`.

---

## 7. Executing the Test Suite

Run the automated `pytest` unit and integration suite:

```bash
pytest -v
```

See [docs/TESTING.md](docs/TESTING.md) for the full 30-scenario test matrix and verification summary.

---

## 8. Deploying to Render (Production with PostgreSQL)

SQLite files on ephemeral hosting filesystems do not persist across redeploys. Use a managed **PostgreSQL** database in production:

1. Push the project repository to **GitHub** (confirm `.env` and `instance/*.db` are ignored by `.gitignore`).
2. In **Render**, create a new **Blueprint** (using the included `render.yaml`) or manually provision:
   - **PostgreSQL Database** (copy its Internal Database URL).
   - **Web Service** connected to your GitHub repository:
     - **Build Command:** `pip install -r requirements.txt`
     - **Start Command:** `flask db upgrade && flask init-db && gunicorn "run:app" --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120`
3. Configure environment variables in Render:
   - `FLASK_APP=run.py`
   - `FLASK_CONFIG=production`
   - `SECRET_KEY` (auto-generated or strong random secret)
   - `DATABASE_URL` (linked to the Render PostgreSQL instance)
   - `SESSION_COOKIE_SECURE=True`
   - *(Optional for Render Free plan without Shell access)* Temporarily add `ADMIN_EMAIL` and `ADMIN_PASSWORD` (plus optional `ADMIN_FULL_NAME`, `ADMIN_PHONE`) so `flask init-db` provisions the initial administrator account on first boot; remove `ADMIN_PASSWORD` from the Render dashboard after confirming login.
4. If using a Render plan with **Shell** access instead of env-based provisioning, open the Render Web Service **Shell** once after initial deployment and run `flask create-admin`.
5. Verify the live site by testing public pages, customer registration, appointment booking, and administrator login over HTTPS.

---

## Project Structure

```text
dreamspace-interiors/
├── app/
│   ├── __init__.py          # App factory, extensions, CLI commands, error handlers
│   ├── decorators.py        # Role-based access control (@customer_required, @admin_required)
│   ├── extensions.py        # SQLAlchemy, LoginManager, CSRFProtect, Migrate
│   ├── models.py            # User, Service, Enquiry, Appointment ORM models
│   ├── seed.py              # Realistic interior design services seeder
│   ├── auth/                # Authentication routes & WTForms
│   ├── public/              # Public website routes & ContactForm
│   ├── customer/            # Customer dashboard, booking, enquiries & profile
│   ├── admin/               # Admin dashboard, service CRUD, enquiry & booking management
│   ├── static/              # Custom CSS, JS, curated interior images, uploads/
│   └── templates/           # Semantic HTML5 Jinja2 templates
├── docs/
│   └── TESTING.md           # Functional testing documentation & scenario mapping
├── migrations/              # Alembic database migrations
├── tests/                   # Pytest fixtures & full-stack test suite
├── config.py                # Environment-based Dev / Test / Prod configs
├── init_db.py               # Standalone DB & admin initializer
├── Procfile                 # Gunicorn startup definition
├── render.yaml              # Render Blueprint (Web Service + PostgreSQL)
├── pytest.ini               # Pytest configuration
├── requirements.txt         # Pinned Python dependencies
├── .env.example             # Sample environment configuration
└── run.py                   # Application entry point
```
