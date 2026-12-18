# Project Architecture

## High-Level Architecture

The system separates **UI presentation** (`app.py`), **agent orchestration** (`src/hrs_revenue_operations/agent/`), **governed data access** (`src/hrs_revenue_operations/mcp/`), and **observability** (Langfuse + Postgres).

```mermaid
flowchart LR
    UI["Streamlit UI (app.py)"] --> Graph["LangGraph (graph.py)"]
    Graph --> LLM["LLM Router (llm_router.py)"]
    Graph --> MCPClient["MCP Client (mcp_client.py)"]
    MCPClient --> MCP["FastMCP Server (server.py)"]
    MCP --> Policies["Policies & Schemas"]
    MCP --> DB["SQLite (data/crm.db)"]
    Graph --> Langfuse["Langfuse Tracing"]
```

## Key Flows

1. **Request A — Pipeline Risk Analysis (`analyze_pipeline`)**:
   - `supervisor_node` classifies intent using only `user_query` (no untrusted CRM text).
   - `pipeline_reader_node` calls `search_opportunities` and `read_activities` via FastMCP, scoped to `user_region="CE"`.
   - Risk analysis summarizes Stage 4 opportunities and activity risks.
2. **Request B — Governed Forecast Proposal (`propose_change`)**:
   - `prepare_forecast_change` validates the candidate change and returns a non-mutating preview + `proposal_hash`.
   - LangGraph `interrupt()` pauses execution for CE Sales Director approval in Tab 2 of `app.py`.
   - On approval, `commit_forecast_change` commits atomically using `record_version`, `proposal_hash`, and `idempotency_key` (with `get_commit_status` for 504/timeout recovery).
3. **Unauthorized Requests (`unauthorized_request`)**:
   - `supervisor_node` routes out-of-region reads (e.g., `OP-105`) or self-approval attempts to `refuse_node` without touching CRM data.

## Deployment Topology (`docker-compose.yml`)

- `db-seed`: Runs `seed_db.py` to initialize `/data/crm.db`.
- `mcp`: Runs FastMCP HTTP server on port `3001` (depends on `db-seed`).
- `langfuse-db` & `langfuse`: Postgres 16 + Langfuse v2 on port `4001`.
- `app`: Streamlit UI.
