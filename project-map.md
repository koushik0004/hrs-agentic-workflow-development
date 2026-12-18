# Project Map

## Directory Structure

```text
.
├── app.py                              # Streamlit UI (Alex & CE Sales Director tabs)
├── seed_db.py                          # SQLite CRM database seeder
├── pyproject.toml                      # Project metadata & dependencies (uv)
├── uv.lock                             # Locked dependency graph
├── Makefile                            # Dev, Docker, and smoke-test commands
├── Dockerfile                          # Container image definition
├── docker-compose.yml                  # Multi-service stack (db-seed, mcp, langfuse, app)
├── Case_Fixtures/                      # Sample CSVs and governed tool contracts
│   ├── activities.csv
│   ├── opportunities.csv
│   └── governed_tool_contracts.json
├── data/
│   └── crm.db                          # Local SQLite CRM database
├── docs/
│   ├── diagras/                        # Architecture & deployment diagrams
│   ├── project-artifacts/              # Lifecycle docs (context, progress, changelog, next steps)
│   └── run-prompts/                    # Prompt notes
├── src/hrs_revenue_operations/
│   ├── __init__.py
│   ├── agent/                          # LangGraph multi-agent orchestration
│   │   ├── graph.py                    # StateGraph, nodes, HITL interrupt(), MemorySaver
│   │   ├── llm_router.py               # Tiered LLM routing & cost tracking
│   │   ├── mcp_client.py               # FastMCP client wrapper
│   │   └── testing-agent.py            # Agent graph smoke test script
│   └── mcp/                            # FastMCP governed CRM server
│       ├── server.py                   # FastMCP app, /health, tool registrations
│       ├── db.py                       # SQLite connection & helpers
│       ├── policies.py                 # Region/role governance policies
│       ├── schemas.py                  # Pydantic request/response schemas
│       ├── read_tools.py               # search_opportunities, read_activities
│       └── write_tools.py              # prepare_forecast_change, commit_forecast_change, get_commit_status
└── tests/
    └── test_governance.py              # Governance & contract unit tests
```

## Entry Points

- **Streamlit UI**: `app.py` (`streamlit run app.py` or via `make app-start`)
- **FastMCP Server**: `src/hrs_revenue_operations/mcp/server.py` (HTTP on port `3001` in Docker, or `stdio` / `8000` default)
- **Database Seeder**: `seed_db.py` (`make seed` or `make docker-seed`)
- **Tests**: `tests/test_governance.py` (`make smoke-test-governance`)
