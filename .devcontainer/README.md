# GitHub Codespaces setup

This configuration runs the workspace in a Linux development container with Python 3.13, Node.js 22, and PostgreSQL 17. Codespaces creates a random local database password in the ignored root `.env` before Compose starts, then installs Python and frontend dependencies. No local Python or Docker installation is needed.

The `OPENAI_API_KEY` is intentionally blank. Add it as a Codespaces secret only when implementing live AI calls; the application scaffold and health check do not require one.
