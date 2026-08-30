"""PF Adapter の境界。

アプリ本体（services / api）は特定 PF の API 仕様に直接依存せず、この interface と
内部共通モデル `VerificationResult` だけを見る。

MVP は Mock のみ。将来 `get_verification`（ポーリング）や `assurance_level` /
`raw_response_reference` を足す想定（CLAUDE.md §5）。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class VerificationResult:
    """PF 固有のレスポンスを正規化した内部共通形式。"""

    provider: str
    external_verification_id: str
    status: str  # "VERIFIED" | "FAILED"
    subject_id: str | None = None
    verified_at: datetime | None = None
    verified_attributes: dict[str, str] = field(default_factory=dict)
    failure_reason_code: str | None = None


class IdentityProviderAdapter(ABC):
    name: str

    @abstractmethod
    def start_verification(self, *, session_id: str, consented_attributes: list[str]) -> str:
        """PF 側の検証を開始し、external_verification_id を返す。"""

    @abstractmethod
    def normalize_callback(self, payload: dict) -> VerificationResult:
        """PF 固有の callback ペイロードを VerificationResult へ変換する。"""
