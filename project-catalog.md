# Project Catalog

## Dependencies (`pyproject.toml`)

- `fastmcp>=2.0.0` — MCP server framework
- `langgraph>=0.2.0` — Stateful multi-agent graph & `interrupt()` HITL
- `langchain>=0.3,<1.0` — LangChain core/integrations
- `openai>=1.50.0` — OpenAI LLM client
- `pydantic>=2.7.0` — Schema validation
- `streamlit>=1.38.0` — Web UI
- `langfuse>=2.50.0,<3` — LLM observability & tracing
- `python-dotenv>=1.0.0` — Environment variable loading
- `pytest>=8.0.0` — Test runner

## Agent Package (`src/hrs_revenue_operations/agent/`)

- `graph.py`:
  - `AgentState` (`TypedDict`) — Shared graph state (caller context, routing, opportunities, activities, proposal, approval, commit, cost log).
  - `supervisor_node`, `refuse_node`, `pipeline_reader_node`, and downstream risk/governance/write nodes + `build_graph()`.
- `llm_router.py`: `call_llm()`, `LLMCallResult` — Tiered LLM invocation and token/cost accounting.
- `mcp_client.py`: `call_mcp_tool()` — Calls FastMCP server tools.
- `testing-agent.py`: CLI smoke test for the agent graph.

## MCP Package (`src/hrs_revenue_operations/mcp/`)

- `server.py`: Registers `FastMCP` instance, `/health` route, and 5 governed tools:
  - `search_opportunities(req: SearchOpportunitiesRequest)`
  - `read_activities(req: ReadActivitiesRequest)`
  - `prepare_forecast_change(req: PrepareProposalRequest)`
  - `commit_forecast_change(req: CommitForecastRequest)`
  - `get_commit_status(req: CommitStatusRequest)`
- `schemas.py`: Pydantic request models for all 5 MCP tools.
- `policies.py`: Governance and region/role authorization checks.
- `read_tools.py`: `search_opportunities_impl`, `read_activities_impl`.
- `write_tools.py`: `prepare_forecast_change_impl`, `commit_forecast_change_impl`, `get_commit_status_impl`.
- `db.py`: SQLite database access layer.

## Tests

- `tests/test_governance.py`: Governance, policy, and contract test suite.
