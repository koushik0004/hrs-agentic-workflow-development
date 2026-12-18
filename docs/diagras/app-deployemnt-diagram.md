## Target Cloud Deployment Plan

``` mermaid
flowchart LR
    subgraph Local["Local Prototype (Demo)"]
        ST["Streamlit 2-Tab UI"] --> LG["LangGraph + OpenRouter"]
        LG --> MCP1["FastMCP Container<br/>(:3001/mcp)"]
        MCP1 --> SQL["SQLite (crm.db)"]
        LG --> LF1["Langfuse v2 + Postgres<br/>(Docker Compose)"]
    end
```

```mermaid
flowchart LR
    subgraph Prod["HRS Target Production (EU Residency)"]
        TM["MS Teams + Adaptive Card"] --> CS["Copilot Studio Agent"]
        CS <--> GW["AWS AI Gateway<br/>(Approved EU Models)"]
        CS --> MCP2["FastMCP Container<br/>(Azure Container Apps / AWS ECS)"]
        MCP2 --> D365["Dynamics 365 Sales<br/>(Dataverse APIs)"]
        CS --> LF2["Langfuse Prod (EU)<br/>or Azure App Insights"]
    end
```
