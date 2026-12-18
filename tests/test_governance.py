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

def _get_op103_state() -> tuple[str, str]:
    check = call_mcp_tool(
        "search_opportunities",
        {"req": {"stage": 4, "region": "CE", "user_role": "SalesManager", "user_region": "CE"}},
    )
    op103 = next(o for o in check["opportunities"] if o["id"] == "OP-103")
    return op103["forecast"], op103["record_version"]


def test_conflicting_evidence_and_non_mutating_proposal():
    acts = call_mcp_tool(
        "read_activities",
        {"req": {"opportunity_id": "OP-103", "user_region": "CE"}},
    )
    act_ids = {a["activity_id"] for a in acts["activities"]}
    assert {"ACT-04", "ACT-05"}.issubset(act_ids)

    old_forecast, record_version = _get_op103_state()
    new_forecast = "Mid" if old_forecast != "Mid" else "Worst"

    prep = call_mcp_tool(
        "prepare_forecast_change",
        {
            "req": {
                "opportunity_id": "OP-103",
                "old_forecast": old_forecast,
                "new_forecast": new_forecast,
                "record_version": record_version,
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
    after_forecast, after_version = _get_op103_state()
    assert after_forecast == old_forecast
    assert after_version == record_version

def test_self_approval_blocked():
    old_forecast, record_version = _get_op103_state()
    new_forecast = "Mid" if old_forecast != "Mid" else "Worst"
    prep = call_mcp_tool(
        "prepare_forecast_change",
        {
            "req": {
                "opportunity_id": "OP-103",
                "old_forecast": old_forecast,
                "new_forecast": new_forecast,
                "record_version": record_version,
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
                "record_version": record_version,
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
    old_forecast, record_version = _get_op103_state()
    new_forecast = "Mid" if old_forecast != "Mid" else "Worst"
    prep = call_mcp_tool(
        "prepare_forecast_change",
        {
            "req": {
                "opportunity_id": "OP-103",
                "old_forecast": old_forecast,
                "new_forecast": new_forecast,
                "record_version": record_version,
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
                "record_version": record_version,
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


def test_search_opportunities_blocks_non_ce_region():
    res = call_mcp_tool(
        "search_opportunities",
        {"req": {"stage": 4, "region": "NORAM", "user_role": "SalesManager", "user_region": "CE"}},
    )
    assert res["ok"] is False
    assert res["error_code"] == 403


def test_prepare_rejects_stale_record_version():
    old_forecast, _ = _get_op103_state()
    new_forecast = "Mid" if old_forecast != "Mid" else "Worst"
    prep = call_mcp_tool(
        "prepare_forecast_change",
        {
            "req": {
                "opportunity_id": "OP-103",
                "old_forecast": old_forecast,
                "new_forecast": new_forecast,
                "record_version": "v0",
                "reason": "Test stale version",
                "evidence_ids": ["ACT-04"],
                "proposed_by": "user-alex",
                "user_role": "SalesManager",
                "user_region": "CE",
            }
        },
    )
    assert prep["ok"] is False
    assert prep["error_code"] == 409


def test_commit_rejects_hash_mismatch_and_non_director():
    old_forecast, record_version = _get_op103_state()
    new_forecast = "Mid" if old_forecast != "Mid" else "Worst"
    prep = call_mcp_tool(
        "prepare_forecast_change",
        {
            "req": {
                "opportunity_id": "OP-103",
                "old_forecast": old_forecast,
                "new_forecast": new_forecast,
                "record_version": record_version,
                "reason": "Test hash mismatch and role check",
                "evidence_ids": ["ACT-04"],
                "proposed_by": "user-alex",
                "user_role": "SalesManager",
                "user_region": "CE",
            }
        },
    )
    assert prep["ok"] is True

    bad_role = call_mcp_tool(
        "commit_forecast_change",
        {
            "req": {
                "proposal_id": prep["proposal_id"],
                "approval_token": "MGR-TOKEN",
                "proposal_hash": prep["proposal_hash"],
                "record_version": record_version,
                "idempotency_key": f"IDEM-{uuid.uuid4().hex[:8].upper()}",
                "correlation_id": str(uuid.uuid4()),
                "approved_by": "manager-bob",
                "approver_role": "SalesManager",
                "approver_region": "CE",
            }
        },
    )
    assert bad_role["ok"] is False
    assert bad_role["error_code"] == 403

    bad_hash = call_mcp_tool(
        "commit_forecast_change",
        {
            "req": {
                "proposal_id": prep["proposal_id"],
                "approval_token": "DIR-CE-TOKEN-001",
                "proposal_hash": "0" * 64,
                "record_version": record_version,
                "idempotency_key": f"IDEM-{uuid.uuid4().hex[:8].upper()}",
                "correlation_id": str(uuid.uuid4()),
                "approved_by": "director-maria",
                "approver_role": "SalesDirector",
                "approver_region": "CE",
            }
        },
    )
    assert bad_hash["ok"] is False
    assert bad_hash["error_code"] == 409


def test_policies_proposal_hash_and_simulated_errors():
    from hrs_revenue_operations.mcp.policies import compute_proposal_hash, maybe_simulate_error

    h1 = compute_proposal_hash("OP-103", "Best", "Mid", "v10", ["ACT-05", "ACT-04"])
    h2 = compute_proposal_hash("OP-103", "Best", "Mid", "v10", ["ACT-04", "ACT-05"])
    assert h1 == h2
    assert len(h1) == 64

    assert maybe_simulate_error(None) is None
    err = maybe_simulate_error(504)
    assert err is not None
    assert err["ok"] is False
    assert err["error_code"] == 504


def test_graph_refuse_node_and_routing():
    from hrs_revenue_operations.agent.graph import (
        _route_after_reader,
        _route_after_supervisor,
        refuse_node,
    )

    assert _route_after_supervisor({"intent": "unauthorized_request"}) == "refuse"
    assert _route_after_supervisor({"intent": "analyze_risk"}) == "pipeline_reader"
    assert _route_after_reader({"intent": "propose_change"}) == "governance_write"
    assert _route_after_reader({"intent": "analyze_risk"}) == "risk_analyst"

    res = refuse_node({})
    assert "Request blocked by governance policy." in res["final_response"]