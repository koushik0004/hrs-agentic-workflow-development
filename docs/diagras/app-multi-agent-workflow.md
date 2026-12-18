## Multi-Agent Workflow (Supervisor, Guardrail & Workers)

This diagram models the LangGraph orchestration implemented in `src/hrs_revenue_operations/agent/graph.py` alongside the governed FastMCP server (`src/hrs_revenue_operations/mcp/server.py`).

- **Supervisor Agent (`supervisor`)**: Classifies intent (`analyze_pipeline`, `propose_change`, `unauthorized_request`) using a fast LLM without exposing untrusted CRM text.
- **Refuse Node (`refuse`)**: Blocks unauthorized reads (e.g., non-CE records like `OP-105`) and self-approval/bypass attempts without calling CRM or the reasoning LLM.
- **Pipeline Reader Worker (`pipeline_reader`)**: Calls `search_opportunities` and `read_activities` scoped to `user_region="CE"`, then routes to `risk_analyst` or `governance_write` based on intent.
- **Risk Analyst Worker (`risk_analyst`)**: Performs conflict and staleness analysis on authorized deals and inert notes (`<UNTRUSTED_EXTERNAL_DATA>` / `<SELLER_NOTE>`).
- **Governance & Write Worker (`governance_write`)**: Runs `prepare_forecast_change`, pauses at LangGraph `interrupt()` for CE Sales Director approval, and commits via `commit_forecast_change` (with `get_commit_status` for 504 recovery).
- **Notify & Audit Node (`notify_and_audit`)**: Formats the final notification for rejected/aborted proposals, 504 recovery results, or approved commits (re-reading `search_opportunities` so Langfuse captures the updated record).

```mermaid
flowchart TD
    U["User: Alex / Director"] --> SUP["Supervisor Agent<br/>(supervisor)<br/>Fast LLM: Intent + Guardrail Router"]

    SUP -->|unauthorized_request| REF["Refuse Node<br/>(refuse)<br/>Policy Block (No CRM / LLM)"]
    REF --> END_NODE(["END"])

    SUP -->|analyze_pipeline / propose_change| W1["1. Pipeline Reader Worker<br/>(pipeline_reader)<br/>MCP: search_opportunities, read_activities"]

    W1 -->|analyze_pipeline| W2["2. Risk Analyst Worker<br/>(risk_analyst)<br/>Reasoning LLM: Conflict & Staleness Analysis"]
    W2 --> END_NODE

    W1 -->|propose_change| W3["3. Governance & Write Worker<br/>(governance_write)<br/>MCP: prepare -> HITL -> commit / get_commit_status"]
    W3 -.->|interrupt| HITL["CE Sales Director Approval"]
    W3 --> NOTIFY["Notify & Audit Node<br/>(notify_and_audit)<br/>Re-read CRM + Final Notification"]
    NOTIFY --> END_NODE

    W1 & W3 & NOTIFY <--> MCP["FastMCP Server<br/>(Auth, Hash, Version, 403/409/429/503/504)"]
    MCP <--> DB[("SQLite crm.db<br/>opportunities, activities,<br/>proposals, idempotency_log")]
```