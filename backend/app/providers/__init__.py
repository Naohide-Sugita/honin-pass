"""PF Adapter の取得口。MVP は Mock 固定。将来ここで provider 名から実装を選ぶ。"""

from app.providers.base import IdentityProviderAdapter, VerificationResult
from app.providers.mock import PROVIDER_NAME, MockJpkiProviderAdapter

_ADAPTERS: dict[str, IdentityProviderAdapter] = {
    PROVIDER_NAME: MockJpkiProviderAdapter(),
}


def get_provider(name: str | None = None) -> IdentityProviderAdapter:
    """provider 名から Adapter を返す。未指定は MVP の既定（Mock）。"""
    if name is None:
        return _ADAPTERS[PROVIDER_NAME]
    try:
        return _ADAPTERS[name]
    except KeyError as exc:
        raise ValueError(f"unknown provider: {name}") from exc


__all__ = [
    "IdentityProviderAdapter",
    "VerificationResult",
    "get_provider",
    "PROVIDER_NAME",
]
