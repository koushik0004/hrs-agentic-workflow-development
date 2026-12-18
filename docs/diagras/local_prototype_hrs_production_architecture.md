# Local Prototype and HRS Target Production Architecture

``` mermaid
flowchart LR
    subgraph Local["Local Prototype (Demo)"]
        ST["Streamlit 2-Tab UI"] --> LG["LangGraph + OpenRouter"]
        LG --> MCP1["FastMCP Container<br/>(:3001/mcp)"]
        MCP1 --> SQL["SQLite (crm.db)"]
        LG --> LF1["Langfuse v2 + Postgres<br/>(Docker Compose)"]
    end

    subgraph Prod["HRS Target Production (EU Residency)"]
        TM["MS Teams + Adaptive Card"] --> CS["Copilot Studio Agent"]
        CS <--> GW["AWS AI Gateway<br/>(Approved EU Models)"]
        CS --> MCP2["FastMCP Container<br/>(Azure Container Apps / AWS ECS)"]
        MCP2 --> D365["Dynamics 365 Sales<br/>(Dataverse APIs)"]
        CS --> LF2["Langfuse Prod (EU)<br/>or Azure App Insights"]
    end
```

## Mermaid compatibility fixes

-   Use `subgraph ID["Title"]` without a space between the ID and `[` to
    avoid parser-version inconsistencies.
-   Keep node labels containing punctuation or parentheses inside
    quotes.
-   Use Mermaid-supported `<br/>` tags for line breaks inside node
    labels.
-   Keep the diagram inside a fenced `mermaid` code block.
