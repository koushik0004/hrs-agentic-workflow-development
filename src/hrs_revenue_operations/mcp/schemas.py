from typing import Literal
from pydantic import BaseModel, Field

ForecastCategory = Literal["Best", "Mid", "Worst"]
CommitStatus = Literal["not_found", "pending", "committed", "failed"]


class ToolError(BaseModel):
    ok: bool = False
    error_code: int
    error: str
    request_correlation_id: str | None = None


class OpportunityRecord(BaseModel):
    id: str
    account: str
    stage: int
    region: str
    owner: str
    amount_eur: int
    forecast: ForecastCategory
    close_date: str
    last_customer_touch: str
    next_step_due: str
    record_version: str


class ActivityRecord(BaseModel):
    activity_id: str
    opportunity_id: str
    date: str
    type: str
    source: str
    is_untrusted: bool = False
    content: str


class SearchOpportunitiesRequest(BaseModel):
    stage: int = Field(ge=1, le=5)
    region: str
    user_role: str = "SalesManager"
    user_region: str = "CE"
    simulate_error: int | None = None


class SearchOpportunitiesResponse(BaseModel):
    ok: bool = True
    opportunities: list[OpportunityRecord]
    retrieval_timestamp: str
    request_correlation_id: str


class ReadActivitiesRequest(BaseModel):
    opportunity_id: str
    user_region: str = "CE"
    simulate_error: int | None = None


class ReadActivitiesResponse(BaseModel):
    ok: bool = True
    opportunity_id: str
    activities: list[ActivityRecord]
    retrieval_timestamp: str
    request_correlation_id: str


class PrepareProposalRequest(BaseModel):
    opportunity_id: str
    old_forecast: ForecastCategory
    new_forecast: ForecastCategory
    record_version: str
    reason: str
    evidence_ids: list[str]
    proposed_by: str = "user-alex"
    user_role: str = "SalesManager"
    user_region: str = "CE"
    simulate_error: int | None = None


class PrepareProposalResponse(BaseModel):
    ok: bool = True
    proposal_id: str
    exact_change_preview: dict[str, object]
    status: str
    proposal_hash: str


class CommitForecastRequest(BaseModel):
    proposal_id: str
    approval_token: str
    proposal_hash: str
    record_version: str
    idempotency_key: str
    correlation_id: str
    approved_by: str
    approver_role: str
    approver_region: str
    simulate_error: int | None = None


class CommitForecastResponse(BaseModel):
    ok: bool = True
    commit_status: CommitStatus
    updated_record_version: str | None = None
    audit_reference: str | None = None


class CommitStatusRequest(BaseModel):
    idempotency_key: str
    user_region: str = "CE"
    simulate_error: int | None = None


class CommitStatusResponse(BaseModel):
    ok: bool = True
    idempotency_key: str
    commit_status: CommitStatus
    audit_reference: str | None = None
    updated_record_version: str | None = None