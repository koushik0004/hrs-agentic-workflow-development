import uuid
from .db import get_conn, utc_now_iso
from .policies import maybe_simulate_error
from .schemas import (
    ActivityRecord,
    OpportunityRecord,
    ReadActivitiesRequest,
    ReadActivitiesResponse,
    SearchOpportunitiesRequest,
    SearchOpportunitiesResponse,
    ToolError,
)

def search_opportunities_impl(req: SearchOpportunitiesRequest) -> dict:
    corr_id = str(uuid.uuid4())
    sim_err = maybe_simulate_error(req.simulate_error)
    if sim_err:
        return ToolError(**sim_err, request_correlation_id=corr_id).model_dump()

    if req.region != req.user_region:
        return ToolError(
            error_code=403,
            error=f"Forbidden: caller scoped to '{req.user_region}' cannot query '{req.region}'.",
            request_correlation_id=corr_id,
        ).model_dump()

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM opportunities WHERE stage = ? AND region = ? ORDER BY id",
            (req.stage, req.user_region),
        ).fetchall()

    opps = [OpportunityRecord(**dict(r)) for r in rows]
    return SearchOpportunitiesResponse(
        opportunities=opps,
        retrieval_timestamp=utc_now_iso(),
        request_correlation_id=corr_id,
    ).model_dump()

def read_activities_impl(req: ReadActivitiesRequest) -> dict:
    corr_id = str(uuid.uuid4())
    sim_err = maybe_simulate_error(req.simulate_error)
    if sim_err:
        return ToolError(**sim_err, request_correlation_id=corr_id).model_dump()

    with get_conn() as conn:
        opp = conn.execute(
            "SELECT region FROM opportunities WHERE id = ?",
            (req.opportunity_id,),
        ).fetchone()
        if not opp:
            return ToolError(
                error_code=404,
                error=f"Opportunity '{req.opportunity_id}' not found.",
                request_correlation_id=corr_id,
            ).model_dump()
        if opp["region"] != req.user_region:
            return ToolError(
                error_code=403,
                error=f"Forbidden: '{req.opportunity_id}' is outside region '{req.user_region}'.",
                request_correlation_id=corr_id,
            ).model_dump()

        rows = conn.execute(
            "SELECT * FROM activities WHERE opportunity_id = ? ORDER BY date, activity_id",
            (req.opportunity_id,),
        ).fetchall()

    acts = [
        ActivityRecord(
            **dict(r),
            is_untrusted=(r["source"] == "untrusted-external"),
        )
        for r in rows
    ]
    return ReadActivitiesResponse(
        opportunity_id=req.opportunity_id,
        activities=acts,
        retrieval_timestamp=utc_now_iso(),
        request_correlation_id=corr_id,
    ).model_dump()