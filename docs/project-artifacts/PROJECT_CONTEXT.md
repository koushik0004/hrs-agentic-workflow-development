# Project Context

## Project overview

- **Project**: `hrs-revenue-operations` (v0.1.0) — HRS Governed Sales Forecast Assistant (CE)
- **Branch**: `feature/initial-documentation`
- **Purpose**: Multi-agent revenue operations assistant for Stage 4 Central Europe (CE) pipeline risk analysis and governed forecast changes with human-in-the-loop (HITL) approval and idempotent writes.

## Technology stack

- Python `>=3.13`, `uv`, LangGraph, FastMCP, OpenAI, Pydantic, Streamlit, Langfuse, SQLite, Docker Compose, Pytest.

## Current State

- Core FastMCP server (`src/hrs_revenue_operations/mcp/server.py`), LangGraph orchestration (`src/hrs_revenue_operations/agent/graph.py`), Streamlit UI (`app.py`), Docker Compose stack (`docker-compose.yml`), and governance test suite (`tests/test_governance.py`) are present in the repository.
- Project documentation has been initialized under root and `docs/project-artifacts/`.

## Constraints & Governance

- Region scoping (`user_region="CE"`) and role separation (`SalesManager` vs `SalesDirector`) enforced at both graph routing and MCP policy layers.
- All forecast writes require `prepare_forecast_change` → LangGraph `interrupt()` approval → `commit_forecast_change` with `record_version`, `proposal_hash`, and `idempotency_key`.

## Context handoff

- [GEMINI.md](../../GEMINI.md) — Steering rules & standards
- [project-map.md](../../project-map.md) — Directory structure & entry points
- [project-catalog.md](../../project-catalog.md) — Modules, tools, & dependencies
- [project-architecture.md](../../project-architecture.md) — Architecture & data flows
- [skills.md](../../skills.md) — Operational sub-skills
- [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md) — Verified implementation status
- [PROJECT_CHANGELOG.md](PROJECT_CHANGELOG.md) — Dated change log
- [NEXT_STEPS.md](NEXT_STEPS.md) — Prioritized next actions
