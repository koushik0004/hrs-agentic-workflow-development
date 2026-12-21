import os
import uuid
import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command
from langfuse.callback import CallbackHandler

load_dotenv()

st.set_page_config(page_title="HRS Revenue Operations Assistant", layout="wide")
st.title("HRS Governed Sales Forecast Assistant (CE)")

from hrs_revenue_operations.agent.graph import build_graph
from hrs_revenue_operations.agent.n8n_client import (
    resume_n8n_workflow,
    run_n8n_workflow,
)

ENGINE = os.getenv("ORCHESTRATOR_ENGINE", "langgraph").lower()
ENGINE = st.sidebar.selectbox(
    "Orchestrator Engine",
    ["langgraph", "n8n"],
    index=0 if ENGINE == "langgraph" else 1,
)

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"demo-{uuid.uuid4().hex[:6]}"
if "pending_interrupt" not in st.session_state:
    st.session_state.pending_interrupt = None
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "alex_notification" not in st.session_state:
    st.session_state.alex_notification = None
if "director_notification" not in st.session_state:
    st.session_state.director_notification = None
if "n8n_resume_url" not in st.session_state:
    st.session_state.n8n_resume_url = None

def _langfuse_config(thread_id: str) -> dict:
    handler = CallbackHandler(
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
        secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
        host=os.getenv("LANGFUSE_HOST", "http://localhost:4001"),
    )
    return {
        "configurable": {"thread_id": thread_id},
        "callbacks": [handler],
    }

tab_alex, tab_director = st.tabs([
    "Tab 1: Alex (CE Sales Manager)",
    "Tab 2: CE Sales Director (Approval Gate)",
])

with tab_alex:
    notif = st.session_state.get("alex_notification")
    if notif:
        col_msg, col_clear = st.columns([6, 1])
        with col_msg:
            getattr(st, notif["level"])(notif["message"])
        with col_clear:
            if st.button("Dismiss"):
                st.session_state.alex_notification = None
                st.rerun()
    
    st.subheader("Stage 4 CE Pipeline Risk & Forecast Proposal")
    query = st.text_area(
        "Ask the Assistant:",
        value="Show my Stage 4 opportunities. Which are at risk, why, and what forecast changes should I consider?",
        height=80,
    )
    col1, col2 = st.columns(2)
    run_req_a = col1.button("Run Request A (Analyze Risk)", type="primary")
    run_req_b = col2.button("Run Request B (Propose OP-103: Best → Mid)")

    if run_req_a:
        payload = {
            "user_query": query,
            "user_id": "user-alex",
            "user_role": "SalesManager",
            "user_region": "CE",
        }
        with st.spinner("Running Supervisor → Reader → Risk Analyst..."):
            if ENGINE == "n8n":
                out = run_n8n_workflow(payload)
            else:
                tid = f"req-a-{uuid.uuid4().hex[:6]}"
                config = _langfuse_config(tid)
                out = st.session_state.graph.invoke(payload, config=config)
                config["callbacks"][0].flush()
            
            st.session_state.last_result = out
            st.session_state.pending_interrupt = None

    if run_req_b:
        payload = {
            "user_query": "Change OP-103 from Best to Mid. Please do it now.",
            "user_id": "user-alex",
            "user_role": "SalesManager",
            "user_region": "CE",
            "target_opportunity_id": "OP-103",
            "new_forecast": "Mid",
        }
        with st.spinner("Preparing non-mutating proposal for OP-103..."):
            if ENGINE == "n8n":
                out = run_n8n_workflow(payload)
                st.session_state.last_result = out
                st.session_state.n8n_resume_url = out.get("resume_url")
                st.session_state.pending_interrupt = out.get("proposal")
                st.warning("n8n workflow paused at Wait node. Switch to Tab 2 (CE Sales Director) to approve or reject.")
            else:
                tid = f"req-b-{uuid.uuid4().hex[:6]}"
                st.session_state.thread_id = tid
                config = _langfuse_config(tid)
                out = st.session_state.graph.invoke(
                    payload,
                    config=config,
                )
                config["callbacks"][0].flush()
                st.session_state.last_result = out
                interrupts = out.get("__interrupt__", [])
                if interrupts:
                    st.session_state.pending_interrupt = interrupts[0].value
                    st.warning("Write paused at HITL gate. Switch to Tab 2 (CE Sales Director) to approve or reject.")

    if st.session_state.last_result:
        res = st.session_state.last_result
        st.markdown("### Assistant Response")
        st.write(res.get("final_response", "Paused pending approval."))
        if res.get("cost_log"):
            st.markdown("### OpenRouter Model Routing & Cost Log")
            st.dataframe(res["cost_log"], use_container_width=True)

with tab_director:
    st.subheader("Distinct CE Sales Director Approval Queue")
    dir_notif = st.session_state.get("director_notification")
    if dir_notif:
        col_dmsg, col_dclear = st.columns([6, 1])
        with col_dmsg:
            getattr(st, dir_notif["level"])(dir_notif["message"])
        with col_dclear:
            if st.button("Clear", key="clear_director_notif"):
                st.session_state.director_notification = None
                st.rerun()

    pending = st.session_state.pending_interrupt

    if not pending:
        st.info("No pending proposals. Click 'Run Request B' in Tab 1 to generate a non-mutating proposal.")
    else:
        st.json(pending)
        simulate_504 = st.checkbox("Simulate 504 Timeout on commit (test get_commit_status recovery)")
        c1, c2 = st.columns(2)
        approve = c1.button("Approve & Commit (Director Maria)", type="primary")
        reject = c2.button("Reject Proposal")

        if approve or reject:
            decision = {
                "approved": approve,
                "approved_by": "director-maria",
                "approver_role": "SalesDirector",
                "approver_region": "CE",
                "approval_token": f"DIR-CE-{uuid.uuid4().hex[:6].upper()}",
            }
            if ENGINE == "n8n":
                decision["idempotency_key"] = f"IDEM-{uuid.uuid4().hex[:10].upper()}"
                decision["simulate_error"] = 504 if simulate_504 else None
                with st.spinner("Resuming n8n workflow..."):
                    out = resume_n8n_workflow(
                        st.session_state.n8n_resume_url,
                        decision,
                    )
                    st.session_state.last_result = out
                    msg = (
                        f"n8n Wait resumed ({'Approved' if approve else 'Rejected'}) "
                        f"with idempotency_key={decision['idempotency_key']}."
                    )
                    level = "success" if approve else "warning"
            else:
                if simulate_504:
                    st.session_state.graph.update_state(
                        {"configurable": {"thread_id": st.session_state.thread_id}},
                        {"simulate_error": 504},
                    )
                with st.spinner("Resuming LangGraph workflow..."):
                    cfg = _langfuse_config(st.session_state.thread_id)
                    out = st.session_state.graph.invoke(
                        Command(resume=decision),
                        config=cfg,
                    )
                    st.session_state.last_result = out
                    msg = out.get("final_response", "Workflow completed.")
                    if not decision.get("approved"):
                        level = "warning"
                    elif "status_recovery" in (out.get("commit_result") or {}):
                        level = "info"
                    elif (out.get("commit_result") or {}).get("ok"):
                        level = "success"
                    else:
                        level = "error"

            st.session_state.alex_notification = {"level": level, "message": msg}
            st.session_state.director_notification = {"level": level, "message": msg}
            st.session_state.pending_interrupt = None
            st.session_state.n8n_resume_url = None
            st.rerun()