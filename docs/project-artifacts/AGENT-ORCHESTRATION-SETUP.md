# Agent Orchestration Setup

This document explains how multi-agent orchestration is implemented in `hrs-revenue-operations`, based on `src/hrs_revenue_operations/agent/graph.py` and `src/hrs_revenue_operations/agent/llm_router.py`.

## Key Findings

1. **No `create_agent` or `create_react_agent`**: Neither LangChain's `create_agent` nor LangGraph's `create_react_agent` is used anywhere in `src/`.
2. **No Separate Sub-Agents**: The project does not spawn autonomous sub-agents or nested compiled sub-graphs.
3. **Single Deterministic `StateGraph` Orchestration**: Multi-agent behavior is implemented as a single compiled LangGraph `StateGraph(AgentState)` in `src/hrs_revenue_operations/agent/graph.py`, where each "agent" or "worker" is a specialized graph node operating on a shared `TypedDict` state (`AgentState`).

## How Multi-Agent Orchestration Works

Instead of giving a single ReAct agent open-ended tool-calling autonomy, the workflow enforces **separation of concerns and governance** through explicit graph nodes, conditional edges, and tiered LLM calls:

- **Shared State (`AgentState`)**: Carries caller context (`user_query`, `user_id`, `user_role`, `user_region`), routing (`intent`), isolated worker payloads (`opportunities`, `activities_by_opp`, `risk_summary`), governance/write state (`target_opportunity_id`, `new_forecast`, `proposal`, `approval_decision`, `commit_result`), and observability (`cost_log`, `final_response`).
- **Tiered LLM Routing (`call_llm`)**: Defined in `src/hrs_revenue_operations/agent/llm_router.py`:
  - `supervisor_node` calls `call_llm(..., tier="fast")` to classify intent (`analyze_pipeline`, `propose_change`, `unauthorized_request`) using only `user_query` (no untrusted CRM text).
  - `risk_analyst_node` calls `call_llm(..., tier="reasoning")` to synthesize pipeline risk from authorized deals and inert-delimited notes (`<UNTRUSTED_EXTERNAL_DATA>` / `<SELLER_NOTE>`).
  - `refuse_node`, `pipeline_reader_node`, `governance_write_node`, and `notify_and_audit_node` are **deterministic Python nodes** (no LLM calls) that enforce policy and invoke governed FastMCP tools via `call_mcp_tool`.
- **Conditional & Direct Routing**:
  - `_route_after_supervisor`: Routes `unauthorized_request` to `refuse`, and `analyze_pipeline` / `propose_change` to `pipeline_reader`.
  - `_route_after_reader`: Routes `propose_change` to `governance_write`, and `analyze_pipeline` to `risk_analyst`.
- **Human-in-the-Loop (HITL) & Checkpointing**:
  - `build_graph()` compiles the graph with `MemorySaver`.
  - `governance_write_node` pauses execution with `langgraph.types.interrupt()` after `prepare_forecast_change` so a CE Sales Director can approve or reject before `commit_forecast_change` runs.

## Orchestration Flow (`TD` Orientation)

```mermaid
flowchart TD
    START_NODE(["START"]) --> SUP["supervisor_node<br/>(Fast LLM: tier='fast')<br/>Intent Classification"]

    SUP -->|"_route_after_supervisor:<br/>unauthorized_request"| REF["refuse_node<br/>(Deterministic Policy Block)"]
    REF --> END_NODE(["END"])

    SUP -->|"_route_after_supervisor:<br/>analyze_pipeline / propose_change"| READER["pipeline_reader_node<br/>(Deterministic MCP: search_opportunities, read_activities)"]

    READER -->|"_route_after_reader:<br/>analyze_pipeline"| ANALYST["risk_analyst_node<br/>(Reasoning LLM: tier='reasoning')<br/>Risk & Staleness Synthesis"]
    ANALYST --> END_NODE

    READER -->|"_route_after_reader:<br/>propose_change"| GOV["governance_write_node<br/>(Deterministic MCP: prepare -> interrupt() HITL -> commit / get_commit_status)"]
    GOV -.->|"langgraph.types.interrupt()"| HITL["CE Sales Director Approval"]
    GOV --> NOTIFY["notify_and_audit_node<br/>(Deterministic Notification + CRM Re-read)"]
    NOTIFY --> END_NODE
```
