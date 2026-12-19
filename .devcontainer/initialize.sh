#!/usr/bin/env bash
set -euo pipefail

# Codespaces runs this before Compose starts. Create a fresh, ignored local env file;
# never commit this generated credential or print it to the terminal.
if [[ ! -f .devcontainer/.env ]]; then
  umask 077
  db_password="$(openssl rand -hex 32)"
  cat > .devcontainer/.env <<EOF
POSTGRES_DB=security_risk_db
POSTGRES_USER=security_app
POSTGRES_PASSWORD=${db_password}
DATABASE_URL=postgresql+psycopg://security_app:${db_password}@db:5432/security_risk_db
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
VITE_API_BASE_URL=http://localhost:8000/api/v1
EOF
fi
