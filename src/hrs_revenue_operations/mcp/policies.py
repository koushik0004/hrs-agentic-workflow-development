import hashlib
import json
from typing import Any

VALID_FORECASTS = {"Best", "Mid", "Worst"}
SIMULATED_ERRORS = {
    403: "Forbidden: caller lacks scope or approval authority.",
    409: "Conflict: record_version is stale or proposal_hash mismatch.",
    429: "Too Many Requests: rate limit exceeded; retry with backoff.",
    503: "Service Unavailable: CRM backend temporarily unreachable.",
    504: "Gateway Timeout: commit outcome unknown; call get_commit_status.",
}


def compute_proposal_hash(
    opportunity_id: str,
    old_forecast: str,
    new_forecast: str,
    record_version: str,
    evidence_ids: list[str],
) -> str:
    payload = {
        "opportunity_id": opportunity_id,
        "old_forecast": old_forecast,
        "new_forecast": new_forecast,
        "record_version": record_version,
        "evidence_ids": sorted(evidence_ids),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def maybe_simulate_error(simulate_error: int | None) -> dict[str, Any] | None:
    if simulate_error is None:
        return None
    msg = SIMULATED_ERRORS.get(simulate_error, f"Simulated error {simulate_error}.")
    return {"ok": False, "error_code": simulate_error, "error": msg}