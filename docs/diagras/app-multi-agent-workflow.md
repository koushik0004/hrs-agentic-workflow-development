## Simple 5-Step Multi-Agent Workflow (Supervisor + 3 Workers)

This diagram models the LangGraph orchestration implemented in `src/hrs_revenue_operations/agent/graph.py` alongside the governed FastMCP server (`src/hrs_revenue_operations/mcp/server.py`).

- **Supervisor Agent**: Classifies intent (`analyze_pipeline`, `propose_change`, `unauthorized_request`) using a fast LLM without exposing untrusted CRM text.
- **Pipeline Reader Worker**: Calls `search_opportunities` and `read_activities` scoped to `user_region="CE"`.
- **Risk Analyst Worker**: Performs conflict and staleness analysis on authorized deals and inert notes.
- **Governance & Write Worker**: Runs `prepare_forecast_change`, pauses at LangGraph `interrupt()` for CE Sales Director approval, and commits via `commit_forecast_change` (with `get_commit_status` for 504 recovery).

```mermaid
flowchart TD
    U[User: Alex / Director] --> SUP["Supervisor Agent<br/>(Fast/Cheap LLM)<br/>Intent + Guardrail Router"]
    SUP -->|Scoped State| W1["1. Pipeline Reader Worker<br/>(Fast LLM)<br/>MCP: search_opportunities, read_activities"]
    SUP -->|Only authorized deals + inert notes| W2["2. Risk Analyst Worker<br/>(Reasoning LLM)<br/>Conflict & Staleness Analysis"]
    SUP -->|Write Intent + Evidence IDs| W3["3. Governance & Write Worker<br/>(Fast LLM + Deterministic Rules)<br/>MCP: prepare -> HITL -> commit / get_commit_status"]
    
    W1 & W2 & W3 <--> MCP["FastMCP Server<br/>(Auth, Hash, Version, 403/409/429/503/504)"]
    MCP <--> DB[("SQLite crm.db<br/>opportunities, activities,<br/>proposals, idempotency_log")]
    
    W3 -.->|interrupt| HITL["CE Sales Director Approval"]
```