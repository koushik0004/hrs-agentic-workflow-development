.PHONY: sync seed seed-env inspect-db docker-seed docker-up docker-down docker-clean docker-logs mcp-inspector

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

# Run: make docker-up
# Builds images if needed and starts all Docker Compose services in detached mode.
docker-up:
	docker compose up -d --build

# Run: make docker-down
# Stops and removes all Docker Compose containers and networks.
docker-down:
	docker compose down

# Run: make docker-clean
# Stops containers and removes all Compose-built images, networks, and volumes.
docker-clean:
	docker compose down --rmi all -v

# Run: make docker-logs
# Streams live logs from all running Docker Compose services.
docker-logs:
	docker compose logs -f

# Run: make mcp-inspector
# Launches the MCP Inspector web UI connected to the local MCP server at http://localhost:3001/mcp.
mcp-inspector:
	npx @modelcontextprotocol/inspector --server-url http://localhost:3001/mcp --transport http
