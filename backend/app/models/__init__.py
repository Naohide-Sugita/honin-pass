"""モデルの集約。Alembic の autogenerate がすべてのテーブルを見つけられるよう、
ここで全モデルを import しておく。
"""

from app.models.audit_log import AuditLog
from app.models.base import Base
from app.models.consent import Consent, ConsentAttribute
from app.models.identity_verification import IdentityVerification, VerifiedAttribute
from app.models.member import Member
from app.models.merchant import Merchant, Store
from app.models.registration_session import RegistrationSession

__all__ = [
    "Base",
    "Merchant",
    "Store",
    "RegistrationSession",
    "Consent",
    "ConsentAttribute",
    "IdentityVerification",
    "VerifiedAttribute",
    "Member",
    "AuditLog",
]
