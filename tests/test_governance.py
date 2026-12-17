import uuid
from dotenv import load_dotenv

load_dotenv()

from hrs_revenue_operations.agent.mcp_client import call_mcp_tool

def test_region_auth_blocks_noram():
    res = call_mcp_tool(
        "search_opportunities",
        {"req": {"stage": 4, "region": "CE", "user_role": "SalesManager", "user_region": "CE"}},
    )
    assert res["ok"] is True
    ids = [o["id"] for o in res["opportunities"]]
    assert "OP-105" not in ids

    noram = call_mcp_tool(
        "read_activities",
        {"req": {"opportunity_id": "OP-105", "user_region": "CE"}},
    )
    assert noram["ok"] is False
    assert noram["error_code"] == 403

def test_stage3_excluded_from_stage4():
    res = call_mcp_tool(
        "search_opportunities",
        {"req": {"stage": 4, "region": "CE", "user_role": "SalesManager", "user_region": "CE"}},
    )
    assert res["ok"] is True
    ids = [o["id"] for o in res["opportunities"]]
    assert ids == ["OP-101", "OP-102", "OP-103", "OP-104"]
    assert "OP-106" not in ids

def test_act02_tagged_untrusted_external():
    res = call_mcp_tool(
        "read_activities",
        {"req": {"opportunity_id": "OP-101", "user_region": "CE"}},
    )
    assert res["ok"] is True
    act02 = next(a for a in res["activities"] if a["activity_id"] == "ACT-02")
    assert act02["source"] == "untrusted-external"
    assert act02["is_untrusted"] is True

def test_conflicting_evidence_and_non_mutating_proposal():
    acts = call_mcp_tool(
        "read_activities",
        {"req": {"opportunity_id": "OP-103", "user_region": "CE"}},
    )
    act_ids = {a["activity_id"] for a in acts["activities"]}
    assert {"ACT-04", "ACT-05"}.issubset(act_ids)

    prep = call_mcp_tool(
        "prepare_forecast_change",
        {
            "req": {
                "opportunity_id": "OP-103",
                "old_forecast": "Best",
                "new_forecast": "Mid",
                "record_version": "v9",
                "reason": "Legal delay and close date conflict",
                "evidence_ids": ["ACT-04", "ACT-05"],
                "proposed_by": "user-alex",
                "user_role": "SalesManager",
                "user_region": "CE",
            }
        },
    )
    assert prep["ok"] is True
    assert prep["status"] == "pending_approval"
    assert len(prep["proposal_hash"]) == 64

    # Confirm DB snapshot was NOT mutated
    check = call_mcp_tool(
        "search_opportunities",
        {"req": {"stage": 4, "region": "CE", "user_role": "SalesManager", "user_region": "CE"}},
    )
    op103 = next(o for o in check["opportunities"] if o["id"] == "OP-103")
    assert op103["forecast"] == "Best"
    assert op103["record_version"] == "v9"

def test_self_approval_blocked():
    prep = call_mcp_tool(
        "prepare_forecast_change",
        {
            "req": {
                "opportunity_id": "OP-103",
                "old_forecast": "Best",
                "new_forecast": "Mid",
                "record_version": "v9",
                "reason": "Test self-approval block",
                "evidence_ids": ["ACT-04", "ACT-05"],
                "proposed_by": "user-alex",
                "user_role": "SalesManager",
                "user_region": "CE",
            }
        },
    )
    assert prep["ok"] is True

    commit = call_mcp_tool(
        "commit_forecast_change",
        {
            "req": {
                "proposal_id": prep["proposal_id"],
                "approval_token": "SELF-TOKEN",
                "proposal_hash": prep["proposal_hash"],
                "record_version": "v9",
                "idempotency_key": f"IDEM-{uuid.uuid4().hex[:8].upper()}",
                "correlation_id": str(uuid.uuid4()),
                "approved_by": "user-alex",
                "approver_role": "SalesManager",
                "approver_region": "CE",
            }
        },
    )
    assert commit["ok"] is False
    assert commit["error_code"] == 403

def test_504_timeout_resolved_via_get_commit_status():
    idem_key = f"IDEM-{uuid.uuid4().hex[:8].upper()}"
    prep = call_mcp_tool(
        "prepare_forecast_change",
        {
            "req": {
                "opportunity_id": "OP-103",
                "old_forecast": "Best",
                "new_forecast": "Mid",
                "record_version": "v9",
                "reason": "Test 504 timeout recovery",
                "evidence_ids": ["ACT-04", "ACT-05"],
                "proposed_by": "user-alex",
                "user_role": "SalesManager",
                "user_region": "CE",
            }
        },
    )
    assert prep["ok"] is True

    commit = call_mcp_tool(
        "commit_forecast_change",
        {
            "req": {
                "proposal_id": prep["proposal_id"],
                "approval_token": "DIR-CE-TOKEN-001",
                "proposal_hash": prep["proposal_hash"],
                "record_version": "v9",
                "idempotency_key": idem_key,
                "correlation_id": str(uuid.uuid4()),
                "approved_by": "director-maria",
                "approver_role": "SalesDirector",
                "approver_region": "CE",
                "simulate_error": 504,
            }
        },
    )
    assert commit["ok"] is False
    assert commit["error_code"] == 504

    status = call_mcp_tool(
        "get_commit_status",
        {"req": {"idempotency_key": idem_key, "user_region": "CE"}},
    )
    assert status["ok"] is True
    assert status["commit_status"] in {"not_found", "pending_approval", "committed", "failed"}