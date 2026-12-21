# Database assets

PostgreSQL 17 is started locally from the root `compose.yaml`. The named Docker volume keeps local database data between restarts. GitHub Codespaces starts the same database service alongside its development container. Do not store secrets in SQL files or commit real data here.

## Schema

The first migration creates these tables:

- `users` — login identity, hashed password storage, global role, and active state.
- `projects` and `project_members` — project metadata, owner, and per-project membership roles.
- `tasks` — work items with project, creator, optional assignee, status, priority, and due date.
- `security_risks` — project risks with optional task context, reporter, category, and workflow status.
- `ai_analyses` — model name, requested-by actor, context snapshot, structured proposal, and processing state. AI results are retained as proposals, not approvals.
- `risk_assessments` — likelihood, impact, backend-calculated score, classification, rationale, and assessor. Database checks enforce the 1–5 factors, multiplication formula, and classification bands.
- `mitigation_actions` — proposed action, assignee, progress state, and separate human approver/timestamp. The database prevents approved/in-progress/completed actions from lacking recorded approval.
- `audit_logs` — actor, action, entity reference, and JSON details.

Tables use UUID identifiers, foreign keys, explicit delete behavior, timestamps, role/status constraints, and indexes for common lookups. The app must still enforce authorization in its service/API layer; database membership roles alone do not authorize a request.

## Migration commands

Run these from the `backend/` directory, after the database is available and `DATABASE_URL` is set:

```bash
../.venv/bin/python -m alembic upgrade head
../.venv/bin/python -m alembic current
```

For a local Windows virtual environment, use `..\.venv\Scripts\python.exe` instead of `../.venv/bin/python`.

SQLAlchemy models are in `backend/app/models/`; migration environment and revisions are in `backend/alembic/`. Tests validate schema creation using in-memory SQLite and risk-scoring rules without requiring PostgreSQL.

## First admin and authentication

Set `JWT_SECRET_KEY` to a random value of at least 32 characters before starting the API. In the Codespace, from the `backend/` directory, create the first admin once:

```bash
../.venv/bin/python -m app.cli create-admin
```

The command prompts for the initial admin email, name, and password. It refuses to run after any user already exists. There is no public registration endpoint. Once initialized, an admin can create accounts at `POST /api/v1/users` and manage roles/active status with `PATCH /api/v1/users/{user_id}`. Users sign in with `POST /api/v1/auth/login`; use the returned bearer token for `GET /api/v1/auth/me` and admin-only user-management endpoints. Access tokens expire after 30 minutes.

If local login credentials are forgotten, run `python -m app.cli reset-password` from the backend directory with the same `DATABASE_URL` used by the API. This local-operator recovery flow prompts for the account email and new password, and writes an audit event; it does not expose a public password-reset endpoint.

## Project API

Authenticated project routes are under `/api/v1/projects`. Admins can view and manage all projects. Project Managers can create projects, own them, update them, manage their members, and delete projects they own. Security Analysts can view only projects where they are a member; they cannot create or change projects. Non-member access returns 404 to avoid disclosing project existence. Project owner and member actions are recorded in `audit_logs`.

- `POST /api/v1/projects`, `GET /api/v1/projects`, `GET /api/v1/projects/{project_id}`
- `PATCH /api/v1/projects/{project_id}`, `DELETE /api/v1/projects/{project_id}`
- `GET /api/v1/projects/{project_id}/members`
- `POST /api/v1/projects/{project_id}/members`, `DELETE /api/v1/projects/{project_id}/members/{member_id}`

## Excel risk analysis preview

Authenticated users can download the workbook template from `GET /api/v1/security-risks/excel-template` and submit `.xlsx` files to `POST /api/v1/security-risks/analyze-excel`. The first sheet must include `serial_number`, `project`, and `description` columns; the upload is limited to 2 MB and 10 non-empty data rows. The project column is free-text context: it may be a new project or a name not yet registered. Analysis requires a configured `OPENAI_API_KEY`.

The API validates AI output, calculates likelihood × impact and the risk classification on the backend, and returns a preview for human review. It does **not** create `security_risks`, assessments, or mitigation actions, and it does not approve or execute recommendations. Re-upload after edits to analyze again. Imported descriptions are sent to the configured OpenAI API for analysis; do not upload confidential or personal information unless your organization permits that data transfer.

Example login request body: `{"email":"admin@example.com","password":"your-password"}`. Do not put credentials in source files or commit them. The public user response never contains password hashes.
