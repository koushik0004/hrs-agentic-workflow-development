from __future__ import annotations

import json
import os
import time
from typing import Any
import httpx
from dotenv import load_dotenv
from langfuse import Langfuse

load_dotenv()

N8N_WEBHOOK_URL = os.getenv(
    "N8N_WEBHOOK_URL",
    "http://n8n:5678/webhook/hrs-revenue-ops",
)

def _get_langfuse() -> Langfuse | None:
    pk = os.getenv("LANGFUSE_PUBLIC_KEY")
    sk = os.getenv("LANGFUSE_SECRET_KEY")
    if not pk or not sk:
        return None
    return Langfuse(
        public_key=pk,
        secret_key=sk,
        host=os.getenv("LANGFUSE_HOST", "http://localhost:4001"),
    )

def _parse_sse_payload(raw: Any) -> dict[str, Any]:
    """Extracts JSON-RPC structuredContent from a FastMCP SSE string."""
    if isinstance(raw, dict):
        if "data" in raw and isinstance(raw["data"], str) and "data:" in raw["data"]:
            return _parse_sse_payload(raw["data"])
        return raw

    if isinstance(raw, str):
        for line in raw.splitlines():
            if line.startswith("data:"):
                try:
                    parsed = json.loads(line[len("data:") :].strip())
                    result = parsed.get("result", parsed)
                    return result.get("structuredContent", result)
                except json.JSONDecodeError:
                    continue
        return {"raw": raw}

    return {"raw": raw}

def run_n8n_workflow(payload: dict[str, Any], timeout: float = 30.0) -> dict[str, Any]:
    """Starts the n8n workflow, parses SSE proposal output, and logs a Langfuse v2 trace."""
    lf = _get_langfuse()
    t0 = time.perf_counter()

    with httpx.Client(timeout=timeout) as client:
        resp = client.post(N8N_WEBHOOK_URL, json=payload)
        resp.raise_for_status()
        data = resp.json()

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    proposal = _parse_sse_payload(data.get("proposal", data))
    resume_url = data.get("resumeUrl") or data.get("resume_url")
    if isinstance(resume_url, str):
        resume_url = resume_url.replace("http://localhost:5678", "http://n8n:5678")

    if lf:
        trace = lf.trace(
            name="n8n-revenue-ops-run",
            input=payload,
            output={"proposal": proposal, "resume_url": resume_url},
            metadata={"engine": "n8n", "latency_ms": latency_ms},
            tags=["n8n", "proposal"],
        )
        trace.span(
            name="n8n_webhook_invoke",
            input=payload,
            output=proposal,
            metadata={"url": N8N_WEBHOOK_URL, "status_code": resp.status_code},
        )
        lf.flush()

    return {
        "engine": "n8n",
        "intent": data.get("intent", "propose_change"),
        "proposal": proposal,
        "resume_url": resume_url,
        "final_response": data.get("final_response", ""),
        "cost_log": data.get("cost_log", []),
    }

def resume_n8n_workflow(
    resume_url: str,
    decision: dict[str, Any],
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Resumes the paused n8n Wait node with Director approval and logs to Langfuse v2."""
    lf = _get_langfuse()
    t0 = time.perf_counter()
    target_url = resume_url.replace("http://localhost:5678", "http://n8n:5678")
    target_url = target_url.replace("/webhook/hrs-revenue-ops/webhook-waiting/", "/webhook-waiting/")

    with httpx.Client(timeout=timeout) as client:
        resp = client.post(target_url, json=decision)
        resp.raise_for_status()
        data = resp.json() if resp.content else {"ok": True}

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)

    if lf:
        lf.trace(
            name="n8n-revenue-ops-resume",
            input={"resume_url": target_url, "decision": decision},
            output=data,
            metadata={"engine": "n8n", "latency_ms": latency_ms},
            tags=["n8n", "hitl-resume"],
        )
        lf.flush()

    return {
        "engine": "n8n",
        "commit_result": data,
        "status_recovery": data.get("status_recovery"),
    }