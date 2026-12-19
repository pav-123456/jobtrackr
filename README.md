# 📋 JobTrackr

A full-stack job application tracker with secure authentication, an analytics dashboard, a JSON API, automated tests, Docker support and CI.

Track every application from **Wishlist → Applied → Interview → Offer / Rejected**, see your interview and offer rates, and export your data anytime.

## Features
- User registration and login (hashed passwords, session auth)
- Per-user data isolation (users can never see or edit each other's records)
- CRUD for applications with server-side validation
- Search by company or role, and filter by status
- One-click status changes from the table
- Analytics dashboard: pipeline doughnut chart, applications-per-month chart, interview and offer rates
- JSON API: `GET /api/applications`, `GET /api/stats`
- CSV export (`/export.csv`)
- CSRF protection on every state-changing request, plus security headers
- Responsive UI with automatic dark mode
- 9 automated tests (pytest), GitHub Actions CI, Dockerfile

## Tech stack
Python 3.12 · Flask · SQLAlchemy (SQLite, swappable to PostgreSQL) · Flask-Login · Jinja2 · Chart.js · pytest · Docker · GitHub Actions · Gunicorn

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py                      # http://127.0.0.1:5000
```

## Run tests
```bash
pytest -v
```

## Run with Docker
```bash
docker build -t jobtrackr .
docker run -p 8000:8000 -e SECRET_KEY=change-me jobtrackr
```

## Configuration
| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | Session signing key (**set in production**) | `dev-change-me` |
| `DATABASE_URL` | SQLAlchemy URL, e.g. `postgresql://user:pass@host/db` | `sqlite:///jobtrackr.db` |

## Project structure
```
app/
  __init__.py      # app factory, CSRF, security headers
  models.py        # User, Application
  auth.py          # register / login / logout
  main.py          # dashboard, CRUD, stats, CSV, JSON API
  templates/       # Jinja2 pages
  static/style.css
tests/test_app.py
Dockerfile · .github/workflows/ci.yml
```

## Deploy free (Render / Railway)
Push to GitHub, create a new Web Service from the repo, set the start command to `gunicorn run:app`, and add `SECRET_KEY` (and optionally `DATABASE_URL`) as environment variables. Add your live link to this README.

## Resume bullets (edit to match your numbers)
- Built **JobTrackr**, a full-stack job-application tracker with Flask, SQLAlchemy and Chart.js, featuring authenticated multi-user accounts, an analytics dashboard, CSV export and a REST-style JSON API.
- Implemented security best practices (password hashing, CSRF protection, per-user authorization checks, input validation), verified by a 9-test pytest suite running in a GitHub Actions CI pipeline.
- Containerised the app with Docker and deployed it with Gunicorn on Render; designed a responsive UI with automatic dark mode.

## Ideas to extend it (great interview talking points)
- Email reminders for follow-ups (APScheduler + SMTP)
- Kanban drag-and-drop board
- Resume-to-job-description keyword matcher using an LLM API
- PostgreSQL + Alembic migrations
