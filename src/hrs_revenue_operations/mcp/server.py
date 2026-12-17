import os
from pathlib import Path
from fastmcp import FastMCP
from starlette.responses import JSONResponse
from dotenv import load_dotenv
from .read_tools import read_activities_impl, search_opportunities_impl
from .schemas import (
    CommitForecastRequest,
    CommitStatusRequest,
    PrepareProposalRequest,
    ReadActivitiesRequest,
    SearchOpportunitiesRequest,
)
from .write_tools import (
    commit_forecast_change_impl,
    get_commit_status_impl,
    prepare_forecast_change_impl,
)

BASE_DIR = Path(__file__).resolve().parents[3]

load_dotenv(BASE_DIR / ".env")
MCP_APP_NAME = os.getenv("MCP_APP_NAME", "hrs-governed-crm-mcp")
mcp = FastMCP(MCP_APP_NAME)


@mcp.custom_route("/health", methods=["GET"])
async def health_check(_request):
    return JSONResponse({"status": "ok", "service": MCP_APP_NAME})


@mcp.tool(name="search_opportunities")
def search_opportunities(req: SearchOpportunitiesRequest) -> dict:
    """Read authorized opportunities matching stage and region."""
    return search_opportunities_impl(req)


@mcp.tool(name="read_activities")
def read_activities(req: ReadActivitiesRequest) -> dict:
    """Read factual activity records for an authorized opportunity (untrusted text tagged)."""
    return read_activities_impl(req)


@mcp.tool(name="prepare_forecast_change")
def prepare_forecast_change(req: PrepareProposalRequest) -> dict:
    """Validate candidate forecast update and return non-mutating preview + proposal_hash."""
    return prepare_forecast_change_impl(req)


@mcp.tool(name="commit_forecast_change")
def commit_forecast_change(req: CommitForecastRequest) -> dict:
    """Commit approved forecast update atomically with version, hash, and idempotency checks."""
    return commit_forecast_change_impl(req)


@mcp.tool(name="get_commit_status")
def get_commit_status(req: CommitStatusRequest) -> dict:
    """Check whether a previously submitted commit succeeded using its idempotency_key."""
    return get_commit_status_impl(req)


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")
    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        host = os.getenv("MCP_HOST", "0.0.0.0")
        port = int(os.getenv("MCP_PORT", "8000"))
        mcp.run(transport="streamable-http", host=host, port=port)