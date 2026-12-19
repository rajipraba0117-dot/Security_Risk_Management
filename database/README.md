# Database assets

PostgreSQL 17 is started locally from the root `compose.yaml`. The named Docker volume keeps local database data between restarts. Do not store secrets in SQL files or commit real data here.

SQLAlchemy metadata and Alembic migration configuration live in `backend/app/db/` and `backend/alembic/`. The initial domain schema will be added in the database-configuration milestone.
