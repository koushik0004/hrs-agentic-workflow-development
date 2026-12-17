import json
import uuid
from .db import get_conn, utc_now_iso
from .policies import compute_proposal_hash, maybe_simulate_error
from .schemas import (
    CommitForecastRequest,
    CommitForecastResponse,
    CommitStatusRequest,
    CommitStatusResponse,
    PrepareProposalRequest,
    PrepareProposalResponse,
    ToolError,
)

def _bump_version(version: str) -> str:
    num = int(version.lstrip("v")) if version.startswith("v") else 0
    return f"v{num + 1}"

def prepare_forecast_change_impl(req: PrepareProposalRequest) -> dict:
    sim_err = maybe_simulate_error(req.simulate_error)
    if sim_err:
        return ToolError(**sim_err).model_dump()

    with get_conn() as conn:
        opp = conn.execute(
            "SELECT region, forecast, record_version FROM opportunities WHERE id = ?",
            (req.opportunity_id,),
        ).fetchone()
        if not opp:
            return ToolError(error_code=404, error=f"Opportunity '{req.opportunity_id}' not found.").model_dump()
        if opp["region"] != req.user_region:
            return ToolError(error_code=403, error=f"Forbidden: '{req.opportunity_id}' is outside '{req.user_region}'.").model_dump()
        if opp["record_version"] != req.record_version:
            return ToolError(
                error_code=409,
                error=f"Conflict: current version is '{opp['record_version']}', got '{req.record_version}'.",
            ).model_dump()

        proposal_id = f"PROP-{uuid.uuid4().hex[:8].upper()}"
        proposal_hash = compute_proposal_hash(
            req.opportunity_id, req.old_forecast, req.new_forecast, req.record_version, req.evidence_ids
        )
        conn.execute(
            """
            INSERT INTO proposals (
                proposal_id, opportunity_id, proposed_by, old_forecast, new_forecast,
                record_version, evidence_ids, rationale, proposal_hash, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (
                proposal_id, req.opportunity_id, req.proposed_by, req.old_forecast, req.new_forecast,
                req.record_version, json.dumps(req.evidence_ids), req.reason, proposal_hash, utc_now_iso(),
            ),
        )
        conn.commit()

    preview = {
        "opportunity_id": req.opportunity_id,
        "old_forecast": req.old_forecast,
        "new_forecast": req.new_forecast,
        "record_version": req.record_version,
        "evidence_ids": req.evidence_ids,
        "reason": req.reason,
        "mutated": False,
    }

    return PrepareProposalResponse(
        proposal_id=proposal_id,
        exact_change_preview=preview,
        status="pending_approval",
        proposal_hash=proposal_hash,
    ).model_dump()

def commit_forecast_change_impl(req: CommitForecastRequest) -> dict:
    sim_err = maybe_simulate_error(req.simulate_error)
    if sim_err:
        return ToolError(**sim_err, request_correlation_id=req.correlation_id).model_dump()
    
    with get_conn() as conn:
        # 1. Idempotency check
        existing = conn.execute(
            "SELECT status, audit_reference, new_record_version FROM idempotency_log WHERE idempotency_key = ?",
            (req.idempotency_key,),
        ).fetchone()
        if existing:
            return CommitForecastResponse(
                commit_status=existing["status"],
                updated_record_version=existing["new_record_version"],
                audit_reference=existing["audit_reference"],
            ).model_dump()
        # 2. Load proposal
        prop = conn.execute("SELECT * FROM proposals WHERE proposal_id = ?", (req.proposal_id,)).fetchone()
        if not prop:
            return ToolError(error_code=404, error="Proposal not found.", request_correlation_id=req.correlation_id).model_dump()

        # 3. Authorization & distinct approver checks
        if req.approver_role != "SalesDirector" or req.approved_by == prop["proposed_by"] or not req.approval_token:
            return ToolError(
                error_code=403,
                error="Forbidden: requires distinct SalesDirector with valid approval_token.",
                request_correlation_id=req.correlation_id,
            ).model_dump()

        # 4. Hash binding check
        if prop["proposal_hash"] != req.proposal_hash:
            return ToolError(
                error_code=409,
                error="Conflict: proposal_hash mismatch.",
                request_correlation_id=req.correlation_id,
            ).model_dump()
        
        # 5. Region & optimistic concurrency check
        opp = conn.execute(
            "SELECT region, record_version FROM opportunities WHERE id = ?",
            (prop["opportunity_id"],),
        ).fetchone()
        if opp["region"] != req.approver_region:
            return ToolError(error_code=403, error="Forbidden: approver region mismatch.", request_correlation_id=req.correlation_id).model_dump()
        if opp["record_version"] != req.record_version or prop["record_version"] != req.record_version:
            return ToolError(
                error_code=409,
                error=f"Conflict: record_version is stale (current '{opp['record_version']}').",
                request_correlation_id=req.correlation_id,
            ).model_dump()

        # 6. Atomic commit
        new_version = _bump_version(opp["record_version"])
        audit_ref = f"AUD-{uuid.uuid4().hex[:10].upper()}"
        now = utc_now_iso()

        conn.execute(
            "UPDATE opportunities SET forecast = ?, record_version = ? WHERE id = ?",
            (prop["new_forecast"], new_version, prop["opportunity_id"]),
        )
        conn.execute(
            "UPDATE proposals SET status = 'committed', approved_by = ?, approval_token = ? WHERE proposal_id = ?",
            (req.approved_by, req.approval_token, req.proposal_id),
        )
        conn.execute(
            """
            INSERT INTO idempotency_log (
                idempotency_key, proposal_id, status, audit_reference, new_record_version, created_at, updated_at
            ) VALUES (?, ?, 'committed', ?, ?, ?, ?)
            """,
            (req.idempotency_key, req.proposal_id, audit_ref, new_version, now, now),
        )
        conn.commit()

    return CommitForecastResponse(
        commit_status="committed",
        updated_record_version=new_version,
        audit_reference=audit_ref,
    ).model_dump()

def get_commit_status_impl(req: CommitStatusRequest) -> dict:
    sim_err = maybe_simulate_error(req.simulate_error)
    if sim_err:
        return ToolError(**sim_err).model_dump()

    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT l.status, l.audit_reference, l.new_record_version, o.region
            FROM idempotency_log l
            JOIN proposals p ON p.proposal_id = l.proposal_id
            JOIN opportunities o ON o.id = p.opportunity_id
            WHERE l.idempotency_key = ?
            """,
            (req.idempotency_key,),
        ).fetchone()

    if not row:
        return CommitStatusResponse(idempotency_key=req.idempotency_key, commit_status="not_found").model_dump()
    if row["region"] != req.user_region:
        return ToolError(error_code=403, error="Forbidden: record outside caller region.").model_dump()

    return CommitStatusResponse(
        idempotency_key=req.idempotency_key,
        commit_status=row["status"],
        audit_reference=row["audit_reference"],
        updated_record_version=row["new_record_version"],
    ).model_dump()