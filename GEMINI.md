# GEMINI.md — Project Steering & Standards

## Project Overview

`hrs-revenue-operations` is a governed multi-agent Sales Forecast Assistant for Central Europe (CE) Stage 4 pipeline risk analysis and forecast change proposals, built with LangGraph, FastMCP, Streamlit, and Langfuse.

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
