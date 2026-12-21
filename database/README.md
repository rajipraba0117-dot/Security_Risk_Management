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
