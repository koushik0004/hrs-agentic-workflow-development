## Application Data Flow

This diagram illustrates the end-to-end data flow for **Request A (Pipeline Risk Analysis)** and **Request B (Governed Forecast Update)** in the target HRS production architecture (mapped locally to Streamlit, LangGraph, FastMCP, and SQLite).

- **Read Path**: `search_opportunities` and `read_activities` filter records to `region=CE` and `stage=4`, tagging unstructured activity notes as untrusted text before LLM reasoning.
- **Write Path**: `prepare_forecast_change` returns a non-mutating `proposal_id` and `proposal_hash`; a distinct approver (CE Sales Director) supplies an approval token before `commit_forecast_change` executes version and idempotency checks.

```mermaid
flowchart TD
    U["Alex (CE Sales Manager)<br/>in MS Teams"] -->|"Prompt A or B"| A["Sales Forecast Assistant<br/>(Copilot Studio)"]
    A -->|"GET (region=CE, stage=4)"| R["Read APIs<br/>search_opportunities<br/>read_activities"]
    R -->|"Filtered facts + untrusted text"| GW["AWS AI Gateway<br/>(Approved EU Models)"]
    GW -->|"Risk summary / recommendation"| U

    A -->|"POST preview (no DB write)"| P["prepare_forecast_change<br/>returns proposal_id + hash"]
    P -->|"Adaptive Card approval request"| DIR["CE Sales Director<br/>(Different Approver)"]
    DIR -->|"Approve + approval_token"| C["commit_forecast_change<br/>checks version + idempotency"]
    C -->|"Updated Dynamics 365"| OUT["Audit ref + confirmation"]
```