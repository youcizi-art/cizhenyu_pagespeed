"""网页性能分析 provider 注册表。

当前实现：Google PageSpeed Insights。
后续可在此注册 Bing / 其它前端性能 API，MCP 工具表面保持不变。
"""

from __future__ import annotations

from .base import AnalyzeRequest, AnalyzeResult, Provider, ProviderInfo
from .google_psi import GooglePageSpeedProvider

_PROVIDERS: dict[str, Provider] = {
    GooglePageSpeedProvider.id: GooglePageSpeedProvider(),
}


def list_providers() -> list[ProviderInfo]:
    return [p.info() for p in _PROVIDERS.values()]


def get_provider(provider_id: str | None = None) -> Provider:
    pid = (provider_id or "").strip().lower()
    if not pid:
        # 默认：环境变量 → google
        import os

        pid = (os.environ.get("PAGESPEED_PROVIDER") or "google").strip().lower()
    if pid not in _PROVIDERS:
        known = ", ".join(sorted(_PROVIDERS))
        raise KeyError(f"未知 provider: {pid}（可用: {known}）")
    return _PROVIDERS[pid]


def analyze(req: AnalyzeRequest) -> AnalyzeResult:
    return get_provider(req.provider).analyze(req)


__all__ = [
    "AnalyzeRequest",
    "AnalyzeResult",
    "Provider",
    "ProviderInfo",
    "analyze",
    "get_provider",
    "list_providers",
]
