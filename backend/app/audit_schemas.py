"""年度核验接口的请求契约。"""
from __future__ import annotations

from pydantic import BaseModel, Field


class PublishPayload(BaseModel):
    checklist_id: str
    # 客户端请求标识：同号入账回执迟到重送时携带同一标识，服务端幂等回放。
    request_id: str | None = None


class VoucherSubmitPayload(BaseModel):
    request_id: str | None = None
    remark: str | None = None


class SupplementPayload(BaseModel):
    report_id: int
    reason: str = Field(default="", max_length=200)
