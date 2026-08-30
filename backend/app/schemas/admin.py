"""管理画面向けの応答スキーマ。

生年月日などの値は `member`（同意・要求・検証の交差済み）経由でのみ返す。
`verified_attributes` は PF が返した生データなので、コードのみ返し値は返さない。
"""

import uuid
from datetime import date, datetime

from pydantic import BaseModel


class SessionListItem(BaseModel):
    session_id: uuid.UUID
    created_at: datetime
    merchant_name: str
    store_name: str
    purpose: str
    status: str
    verification_status: str | None = None
    verification_method: str | None = None
    member_id: uuid.UUID | None = None


class ConsentDetail(BaseModel):
    accepted: bool
    consented_at: datetime
    purpose_snapshot: str
    recipient_snapshot: str
    attributes: list[str]


class VerificationDetail(BaseModel):
    provider: str
    status: str
    subject_id: str | None = None
    verified_at: datetime | None = None
    failure_reason_code: str | None = None
    verified_attribute_codes: list[str]


class MemberDetail(BaseModel):
    member_id: uuid.UUID
    name: str | None = None
    birth_date: date | None = None
    address: str | None = None
    identity_verified: bool
    identity_verified_at: datetime | None = None


class AuditLogItem(BaseModel):
    event_type: str
    actor_type: str
    occurred_at: datetime
    provider: str | None = None
    required_condition: str | None = None
    result: str | None = None
    provided_attributes: dict | None = None
    metadata: dict | None = None


class SessionDetail(SessionListItem):
    required_attributes: list[str]
    expires_at: datetime
    completed_at: datetime | None = None
    consent: ConsentDetail | None = None
    verification: VerificationDetail | None = None
    provided_to_company: list[str]
    member: MemberDetail | None = None
    audit_logs: list[AuditLogItem]


class MemberListItem(BaseModel):
    member_id: uuid.UUID
    merchant_name: str
    source_session_id: uuid.UUID
    name: str | None = None
    birth_date: date | None = None
    address: str | None = None
    identity_verified: bool
    identity_verified_at: datetime | None = None
    created_at: datetime
