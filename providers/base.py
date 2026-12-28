"""Provider 公共类型：统一网页性能分析结果形状。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Protocol


VALID_STRATEGIES = ("mobile", "desktop")
VALID_CATEGORIES = ("performance", "accessibility", "best-practices", "seo")


@dataclass
class ProviderInfo:
    id: str
    name: str
    configured: bool
    description: str = ""
    status: str = "ready"  # ready | missing_credentials | planned


@dataclass
class AnalyzeRequest:
    url: str
    strategy: str = "mobile"
    categories: list[str] | None = None
    locale: str | None = None
    provider: str | None = None
    include_raw: bool = False


@dataclass
class MetricValue:
    id: str
    title: str
    display_value: str | None = None
    score: float | None = None
    numeric_value: float | None = None


@dataclass
class Opportunity:
    id: str
    title: str
    description: str | None = None
    score: float | None = None
    savings_ms: float | None = None
    display_value: str | None = None


@dataclass
class AnalyzeResult:
    provider: str
    url: str
    final_url: str | None = None
    strategy: str = "mobile"
    fetch_time: str | None = None
    scores: dict[str, int | None] = field(default_factory=dict)
    metrics: list[MetricValue] = field(default_factory=list)
    opportunities: list[Opportunity] = field(default_factory=list)
    diagnostics: list[Opportunity] = field(default_factory=list)
    crux_url: dict[str, Any] = field(default_factory=dict)
    crux_origin: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    raw: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if data.get("raw") is None:
            data.pop("raw", None)
        return data


class Provider(Protocol):
    id: str

    def info(self) -> ProviderInfo: ...

    def analyze(self, req: AnalyzeRequest) -> AnalyzeResult: ...


def normalize_strategy(strategy: str | None) -> str:
    s = (strategy or "mobile").strip().lower()
    if s not in VALID_STRATEGIES:
        raise ValueError(f"strategy 须为 mobile 或 desktop，收到: {strategy}")
    return s


def normalize_categories(categories: list[str] | None) -> list[str]:
    if not categories:
        return ["performance", "accessibility", "best-practices", "seo"]
    out: list[str] = []
    for c in categories:
        name = (c or "").strip().lower()
        if not name:
            continue
        if name not in VALID_CATEGORIES:
            raise ValueError(
                f"未知 category: {c}（可用: {', '.join(VALID_CATEGORIES)}）"
            )
        if name not in out:
            out.append(name)
    return out or ["performance"]


def score_to_100(score: Any) -> int | None:
    if score is None:
        return None
    try:
        v = float(score)
    except (TypeError, ValueError):
        return None
    # Lighthouse category score 为 0–1
    if 0.0 <= v <= 1.0:
        return int(round(v * 100))
    return int(round(v))
