from __future__ import annotations

import os
from typing import Any
import httpx
from dotenv import load_dotenv

load_dotenv()

N8N_WEBHOOK_URL = os.getenv(
    "N8N_WEBHOOK_URL",
    "http://n8n:5678/webhook/hrs-revenue-ops",
)

def run_n8n_workflow(payload: dict[str, Any], timeout: float = 30.0) -> dict[str, Any]:
    """Starts the n8n workflow and returns the proposal preview + runtime resumeUrl."""
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(N8N_WEBHOOK_URL, json=payload)
        resp.raise_for_status()
        data = resp.json()

    return {
        "engine": "n8n",
        "intent": data.get("intent", "propose_change"),
        "proposal": data.get("proposal", data),
        "resume_url": data.get("resumeUrl") or data.get("resume_url"),
        "final_response": data.get("final_response", ""),
        "cost_log": data.get("cost_log", []),
    }

def resume_n8n_workflow(
    resume_url: str,
    decision: dict[str, Any],
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Resumes the paused n8n Wait node with Director Maria's approval decision."""
    resume_url = resume_url.replace("http://localhost:5678", "http://n8n:5678")
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(resume_url, json=decision)
        resp.raise_for_status()
        data = resp.json() if resp.content else {"ok": True}

    return {
        "engine": "n8n",
        "commit_result": data,
        "status_recovery": data.get("status_recovery"),
    }