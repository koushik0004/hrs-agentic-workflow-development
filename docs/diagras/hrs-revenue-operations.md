### HRS REVENUE OPERATIONS

High-level governance flow for the HRS Revenue Operations assistant, highlighting the separation between read-only analysis, non-mutating proposal generation, distinct human approval, and idempotent commit with timeout recovery.

- **Guardrails**: Out-of-region reads and self-approvals are blocked before any write occurs.
- **504 Timeout Recovery**: If `commit_forecast_change` times out, `get_commit_status` checks whether the commit succeeded using its `idempotency_key`.

```mermaid
flowchart TD
    U[Alex: CE Sales Manager<br/>MS Teams] --> CS[Copilot Studio Agent<br/>Orchestration & Guardrails]
    CS <--> GW[AWS AI Gateway<br/>Approved EU Models]
    CS -->|1. Read| T1[search_opportunities &<br/>read_activities]
    CS -->|2. Propose| T2[prepare_forecast_change<br/>Non-Mutating Preview + Hash]
    T2 -->|3. Distinct Approver| DIR[CE Sales Director<br/>Human Approval]
    DIR -->|Approval Token| T3[commit_forecast_change<br/>Version + Idempotency Check]
    T3 -.->|On 504 Timeout| T4[get_commit_status]
```