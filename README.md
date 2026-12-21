# AI-Driven Project Security Risk Management System

An academic project scaffold for a human-supervised security risk management system using React, TypeScript, Tailwind CSS, FastAPI, PostgreSQL, SQLAlchemy, Alembic, and the OpenAI API.

## Current milestone

This repository contains the project structure, Codespaces and local development configuration, a responsive React login/dashboard, a FastAPI health-check endpoint, SQLAlchemy domain models, trusted backend risk scoring, an initial Alembic schema migration, backend login/role-protected user management, role-aware project/membership APIs, and an authenticated Excel risk-analysis preview. Task workflows, saved risk management, and AI analysis beyond the spreadsheet preview remain future milestones.

## Prerequisites

- Git
- Node.js 20.19+ or 22.12+ with npm
- Python 3.10+
- Docker Desktop with Docker Compose (or a local PostgreSQL 17 server)

## Initial setup

1. In VS Code, open the integrated terminal at the project root.
2. Copy `.env.example` to `.env`. Change the local database password consistently in `POSTGRES_PASSWORD` and `DATABASE_URL`, and set `JWT_SECRET_KEY` to a random secret (generate one with `openssl rand -hex 32`). Keep `.env` private; it is ignored by Git.
3. Start PostgreSQL: `docker compose up -d db`.
4. Install frontend packages: `cd frontend`, then `npm install`.
5. Create a Python environment from the project root: `python -m venv .venv`.
   - Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
   - Windows Command Prompt: `.venv\Scripts\activate.bat`
6. Install backend packages: `cd backend`, then `python -m pip install -r requirements.txt`.
7. Start the API from the `backend` folder: `python -m uvicorn app.main:app --reload`.
8. In another terminal, start the frontend from the `frontend` folder: `npm run dev`.
9. Confirm the API responds at `http://localhost:8000/health` and open the frontend URL printed by Vite (normally `http://localhost:5173`).

If PowerShell blocks environment activation, either use Command Prompt or invoke the environment's Python directly (`.venv\\Scripts\\python.exe`).

After the backend is running, open `http://127.0.0.1:5173` and sign in with the email address and password assigned by the administrator. The frontend calls the API through Vite's `/api` proxy; the bearer token is kept in the current browser tab's `sessionStorage` and removed when you sign out.

For Excel AI analysis, set `OPENAI_API_KEY` in the ignored local `.env` (or as a Codespaces secret); do not place a key in source code. The spreadsheet's project name is free text and does not need an existing project record. Each uploaded row is sent to the configured OpenAI provider and may incur API charges. Use only data approved for that transfer. Analysis returns a preview; it does not save risks or execute mitigations.

### Run the backend locally without Docker

For a local-only preview, use SQLite instead of PostgreSQL. In one PowerShell terminal at the project root, set a random JWT key and keep using this same terminal so the API retains that key:

```powershell
$env:DATABASE_URL = "sqlite:///./local-dev.db"
$env:JWT_SECRET_KEY = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m app.cli create-admin
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1
```

Enter the admin password twice when prompted; it is not echoed. The API starts after the admin is created. If the admin already exists but its password is forgotten, open a second PowerShell terminal, set `DATABASE_URL` to the same SQLite path, `Set-Location backend`, and run `..\.venv\Scripts\python.exe -m app.cli reset-password`. Local SQLite files are ignored by Git. PostgreSQL remains the target database for Codespaces/deployment.

## Use GitHub Codespaces (no local Python or Docker required)

The `.devcontainer/` configuration prepares a cloud workspace with Python 3.13, Node.js 22, and PostgreSQL 17. Codespaces generates a random development database password into an ignored environment file and installs backend/frontend dependencies when the Codespace is created. No OpenAI key is needed for the current scaffold.

1. Create an empty repository on GitHub (do not initialize it with another README).
2. From this project root, initialize Git and push the project. Replace the URL with the HTTPS URL shown by GitHub:
   - `git init`
   - `git add .`
   - `git commit -m "Initial project scaffold"`
   - `git branch -M main`
   - `git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git`
   - `git push -u origin main`
3. On GitHub, open the repository, select **Code → Codespaces → Create codespace on main**.
4. When setup finishes, start the API in a Codespaces terminal: `cd backend` then `../.venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0`.
5. In a second terminal, start the frontend: `npm --prefix frontend run dev -- --host 0.0.0.0`. Open the forwarded port 5173 link.
6. To run backend tests, from the `backend` folder run `../.venv/bin/python -m pytest`.

Codespaces requires a GitHub account and is subject to the account's included usage/storage limits. Never commit `.env` or add API keys to source code. Add an OpenAI key later as a Codespaces secret if/when live AI analysis is implemented.

## Project map

- `frontend/` — React + TypeScript client, styling, and browser-side configuration.
- `backend/app/api/` — versioned HTTP routes.
- `backend/app/core/` — application settings and shared security/configuration concerns.
- `backend/app/db/` — SQLAlchemy base and database connection setup.
- `backend/app/models/`, `schemas/`, `services/` — reserved layers for data models, API validation, and business logic.
- `backend/alembic/` — database migration environment and revision files.
- `database/` — database-specific notes and future SQL assets.
- `documentation/` — academic design, architecture, and user documentation.
- `tests/` — project-wide test planning; backend smoke tests are under `backend/tests/`.

## Security and project boundaries

- Do not commit `.env`, API keys, database passwords, or real user data.
- AI output will be treated as an untrusted proposal. Backend validation and explicit human approval are required before recommendations affect risk records; the AI must not alter permissions or execute remediation.
- Risk scoring and access control belong to trusted backend logic, not the language model.
- Authentication uses short-lived bearer tokens and Argon2id password hashes. The first admin is created only through the backend CLI while the user table is empty; subsequent accounts are managed by an authenticated admin.

## Development roadmap

1. Project structure and environment setup (current scaffold).
2. Database models and initial migration (implemented; migration still needs to be applied in a running database).
3. Authentication and role-based access control (login screen, session-scoped bearer tokens, first-admin bootstrap, and admin user management implemented).
4. Project management API (implemented; project frontend remains future work).
5. Task management and persistent risk-register workflows.
6. AI-assisted Excel risk preview with backend scoring and human review (implemented; persistent AI analysis workflow remains future work).
7. Mitigation workflows, analytics, audit logging, and role-specific pages.
8. Automated tests, security review, and deployment documentation.
