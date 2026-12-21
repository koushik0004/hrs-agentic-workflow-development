.PHONY: sync seed seed-env docker-seed docker-up docker-down docker-clean docker-logs app-start app-stop app-recreate mcp-inspector smoke-test-mcp smoke-test-inspect-db smoke-test-agent smoke-test-governance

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

# Run: make app-start
# Builds if needed and starts all containers (db-seed, mcp, langfuse-db, langfuse, app) in dependency order.
app-start:
	docker compose up -d --build

# Run: make app-stop
# Stops and removes all application containers and networks.
app-stop:
	docker compose down

# Run: make app-recreate
# Force-recreates the app and n8n containers in detached mode to pick up updated .env or config changes.
app-recreate:
	docker compose up -d --force-recreate app n8n

# Run: make mcp-inspector
# Launches the MCP Inspector web UI connected to the local MCP server at http://localhost:3001/mcp.
mcp-inspector:
	exec npx @modelcontextprotocol/inspector --server-url http://localhost:3001/mcp --transport http

# ==============================================================================
# Smoke Tests
# ==============================================================================

# Run: make smoke-test-mcp
# Runs a smoke test against the MCP server by calling search_opportunities.
smoke-test-mcp:
	uv run python -c "from hrs_revenue_operations.agent.mcp_client import call_mcp_tool;print(call_mcp_tool('search_opportunities',{'req':{'stage':4,'region':'CE','user_region':'CE'}}))"

# Run: make smoke-test-inspect-db
# Prints id, region, stage, forecast, and record_version from data/crm.db opportunities.
smoke-test-inspect-db:
	uv run python -c "import sqlite3; c=sqlite3.connect('data/crm.db'); print(c.execute('SELECT id, region, stage, forecast, record_version FROM opportunities').fetchall())"

# Run: make smoke-test-agent
# Runs the agent graph smoke test script.
smoke-test-agent:
	uv run src/hrs_revenue_operations/agent/testing-agent.py

# Run: make smoke-test-governance
# Runs the agent governance unit tests.
smoke-test-governance:
	uv run pytest tests/test_governance.py -v
