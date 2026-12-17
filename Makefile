.PHONY: sync seed seed-env inspect-db docker-seed

# Run: make sync
# Installs and syncs project dependencies using uv.
sync:
	uv sync

# Run: make seed
# Seeds the local database by running seed_db.py.
seed:
	uv run python seed_db.py

# Run: make seed-env
# Seeds the database using environment variables loaded from .env.
seed-env:
	uv run --env-file .env python seed_db.py

# Run: make inspect-db
# Prints id, region, stage, forecast, and record_version from data/crm.db opportunities.
inspect-db:
	uv run python -c "import sqlite3; c=sqlite3.connect('data/crm.db'); print(c.execute('SELECT id, region, stage, forecast, record_version FROM opportunities').fetchall())"

# Run: make docker-seed
# Runs the db-seed service in a temporary Docker Compose container and removes it afterward.
docker-seed:
	docker compose run --rm db-seed
