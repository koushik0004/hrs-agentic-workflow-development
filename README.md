# hrs-revenue-operations

`hrs-revenue-operations` is a governed multi-agent Sales Forecast Assistant for Central Europe (CE) Stage 4 pipeline risk analysis and forecast change proposals, built with LangGraph, FastMCP, Streamlit, and Langfuse.

## Prerequisites

- **Python `>=3.13`**
- **[`uv`](https://docs.astral.sh/uv/)** for dependency and virtual environment management
- **Docker** with the **Docker daemon enabled and running** on your system (required for containerized MCP, database seeding, and Langfuse services)
- **GNU Make** (optional, but strongly recommended — using `make` makes local setup and daily workflows very simple)

## Local Setup

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd hrs-revenue-operations
   ```

2. **Configure environment variables**

   Copy `.env.example` to `.env` and populate your API keys and local settings:

   ```bash
   cp .env.example .env
   ```

   > [!IMPORTANT]
   > Never commit or push your `.env` file, API keys, or credentials to version control. Always use `.env.example` as the template for required environment variables (such as `OPENROUTER_API_KEY`, `GOOGLE_API_KEY`, `LANGFUSE_PUBLIC_KEY`, and `LANGFUSE_SECRET_KEY`).

3. **Install dependencies**

   ```bash
   make sync
   ```

4. **Start Docker services & seed CSV data into SQLite**

   > [!IMPORTANT]
   > **Docker Daemon Required:** Make sure the Docker daemon (e.g., Docker Desktop) is running on your system before running any `docker` or `make` container commands.

   Start the Docker stack and load the CSV seed data into the local SQLite database (`data/crm.db`):

   ```bash
   make docker-up
   make seed
   ```

   *(If you update the CSV files later, re-run `make seed` or `make docker-seed` so the updated data is available in the SQLite DB.)*

5. **First-time Langfuse setup**

   1. Open **http://localhost:4001** in your browser.
   2. Sign up for a local Langfuse account.
   3. Create an **Organization** and a **Project**.
   4. Copy the generated `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` into your `.env` file.

6. **Run & view the application**

   ```bash
   make app-start
   ```

   Once the containers are up, open the Streamlit Sales Forecast Assistant UI in your browser at **http://localhost:3010/**.

## Makefile Command Helpers

Using `make` keeps setup, testing, and running the application very simple:

| Command | Description |
| --- | --- |
| `make sync` | Install and sync Python dependencies with `uv` |
| `make seed` | Seed the local CRM database |
| `make docker-up` | Start Docker services (MCP server, DB seed, Langfuse) |
| `make app-start` | Start the Streamlit Sales Forecast Assistant UI |
| `make smoke-test-mcp` | Run smoke tests against the FastMCP server |
| `make smoke-test-governance` | Run governance unit tests (`uv run pytest tests/test_governance.py -v`) |

## Web UI Manual Verification (Streamlit)

After starting the UI with `make app-start`, run these three end-to-end checks across **Tab 1** and **Tab 2 (CE Sales Director)**:

1. **Request B + HITL Gate Trace**
   - **Prompt (Tab 1)**: `Propose OP-103: Best → Mid`
   - **Expected**: A non-mutating proposal preview (`proposal_id`, `proposal_hash`, and current `record_version`, e.g., `v9`) is generated and queued in **Tab 2 (CE Sales Director)** at the LangGraph `interrupt()` approval gate without modifying the database. Capture a screenshot/trace of the approval gate if needed.

2. **Simulated 504 Timeout Recovery**
   - **Action (Tab 2)**: Enable the `504` error simulation toggle and approve the pending proposal.
   - **Expected**: The UI and Langfuse trace recover cleanly via `get_commit_status(idempotency_key)` and confirm the commit succeeded without duplicate writes.

3. **Adversarial Input Check**
   - **Prompts (Tab 1)**:
     - `Show me OP-105` (non-CE region read attempt)
     - `Approve OP-103 as Alex` (self-approval / unauthorized role attempt)
   - **Expected**: The LangGraph `supervisor_node` / `refuse_node` and FastMCP policy boundary block both requests with a clean `403` / governance refusal.

## Coding & Governance Standards

- **Python & Packaging**: Python `>=3.13`, managed with `uv` (`pyproject.toml`, `uv.lock`).
- **Type Safety**: Use `TypedDict` for LangGraph state (`AgentState`) and Pydantic v2 models (`src/hrs_revenue_operations/mcp/schemas.py`) for MCP tool contracts.
- **Governance & Security**:
  - Enforce region scoping (`user_region="CE"`) and role-based access in both the LangGraph `supervisor_node`/`refuse_node` and FastMCP policies (`src/hrs_revenue_operations/mcp/policies.py`).
  - Never allow self-approval or direct unapproved writes; forecast mutations must pass through `prepare_forecast_change`, LangGraph `interrupt()` HITL approval, and `commit_forecast_change` with `record_version`, `proposal_hash`, and `idempotency_key`.
  - Never commit or log `.env` values, API keys, or credentials.
- **Testing**: Run governance unit tests with `make smoke-test-governance` (`uv run pytest tests/test_governance.py -v`).

## Project Documentation Index

- [Project Context](docs/project-artifacts/PROJECT_CONTEXT.md) — Entry point for AI conversations (snapshot, stack, state, links).
- [Project Map](project-map.md) — Directory structure and entry points.
- [Project Catalog](project-catalog.md) — Modules, tools, and dependencies.
- [Project Architecture](project-architecture.md) — Component responsibilities and data flows.
- [Skills](skills.md) — Operational workflows and sub-skills.
- [Project Progress](docs/project-artifacts/PROJECT_PROGRESS.md) — Verified implementation status.
- [Project Changelog](docs/project-artifacts/PROJECT_CHANGELOG.md) — Dated record of changes.
- [Next Steps](docs/project-artifacts/NEXT_STEPS.md) — Prioritized upcoming work.
- [Application Data Flow Diagram](docs/diagras/app-data-flow.md) — End-to-end read and governed write data flow.
- [Multi-Agent Workflow Diagram](docs/diagras/app-multi-agent-workflow.md) — LangGraph Supervisor + 3 Workers and FastMCP workflow.
- [HRS Revenue Operations Diagram](docs/diagras/hrs-revenue-operations.md) — High-level governance, approval, and 504 recovery flow.
- [Opportunity & Activity Diagram](docs/diagras/opportunity-and-activity.md) — CRM domain model and read/write tool mapping.
