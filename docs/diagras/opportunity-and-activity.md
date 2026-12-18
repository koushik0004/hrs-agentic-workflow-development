## Opportunity & Activity

Domain model and tool mapping for the CRM fixtures (`Case_Fixtures/opportunities.csv` and `Case_Fixtures/activities.csv`) seeded into `data/crm.db` by `seed_db.py`.

- **Opportunity**: Structured deal snapshot (`amount`, `stage`, `forecast`, `close_date`, `record_version`).
- **Activities**: Unstructured evidence (`calls`, `notes`, `emails`) linked `1:Many` by opportunity `id` and tagged as untrusted text when read.
- **Tool Boundaries**: Read tools (`search_opportunities`, `read_activities`) fetch and filter; safe-write tools (`prepare_forecast_change`, `commit_forecast_change`, `get_commit_status`) enforce version, hash, and idempotency checks.

```mermaid
---
config:
  theme: mc
---
flowchart TD
    OPP["Opportunity (opportunities.csv)<br/>Structured Snapshot:<br/>amount, stage, forecast, close_date"]
    ACT["Activities (activities.csv)<br/>Unstructured Evidence:<br/>calls, notes, emails (some untrusted)"]
    READ["Read Tools (GET)<br/>search_opportunities<br/>read_activities"]
    WRITE["Safe-Write Tools (POST/GET)<br/>prepare_forecast_change<br/>commit_forecast_change<br/>get_commit_status"]

    OPP -- "1 : Many (linked by id)" --> ACT
    READ -- "fetches & filters" --> OPP
    READ -- "fetches as untrusted text" --> ACT
    OPP -- "proposes & commits update" --> WRITE
```