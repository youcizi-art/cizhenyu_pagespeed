"""Google PageSpeed Insights API v5 provider.

文档: https://developers.google.com/speed/docs/insights/v5/get-started
控制台: https://pagespeed.web.dev/

API Key 解析顺序（与其它 Google Cloud API Key 工具可共用）:
  1. GOOGLE_PSI_API_KEY / PAGESPEED_GOOGLE_API_KEY
  2. GOOGLE_API_KEY（通用 Google Cloud API Key）
  3. CIZHENYU_AUTH_DIR/pagespeed.json → googleApiKey / apiKey
  4. CIZHENYU_AUTH_DIR/google/api_key.json → apiKey（跨工具共享）
"""

from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .base import (
    AnalyzeRequest,
    AnalyzeResult,
    MetricValue,
    Opportunity,
    ProviderInfo,
    normalize_categories,
    normalize_strategy,
    score_to_100,
)

API_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

# Lab 核心指标（与 pagespeed.web.dev 对齐）
CORE_METRIC_IDS = (
    "first-contentful-paint",
    "largest-contentful-paint",
    "total-blocking-time",
    "cumulative-layout-shift",
    "speed-index",
    "interactive",
)


class GooglePsiError(RuntimeError):
    pass


def _auth_dir() -> Path | None:
    for key in ("CIZHENYU_AUTH_DIR", "SEOGEO_AUTH_DIR"):
        raw = os.environ.get(key, "").strip()
        if raw:
            return Path(raw)
    return None


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def resolve_api_key() -> str:
    for env_name in (
        "GOOGLE_PSI_API_KEY",
        "PAGESPEED_GOOGLE_API_KEY",
        "GOOGLE_API_KEY",
    ):
        val = os.environ.get(env_name, "").strip()
        if val:
            return val

    base = _auth_dir()
    if not base:
        raise GooglePsiError(
            "未配置 Google PageSpeed API Key（GOOGLE_PSI_API_KEY / CIZHENYU_AUTH_DIR）"
        )

    pagespeed_path = base / "pagespeed.json"
    if pagespeed_path.is_file():
        conf = _read_json(pagespeed_path)
        key = (
            conf.get("googleApiKey")
            or conf.get("apiKey")
            or conf.get("api_key")
            or ""
        ).strip()
        if key:
            return key

    shared = base / "google" / "api_key.json"
    if shared.is_file():
        conf = _read_json(shared)
        key = (conf.get("apiKey") or conf.get("api_key") or "").strip()
        if key:
            return key

    raise GooglePsiError(
        "找不到 Google PageSpeed API Key。"
        "请在工具配置中填写，或写入 credentials/google/api_key.json（可与其它 Google Cloud API Key 工具共用）。"
    )


def is_configured() -> bool:
    try:
        resolve_api_key()
        return True
    except GooglePsiError:
        return False


def _crux_block(experience: dict[str, Any] | None) -> dict[str, Any]:
    if not experience:
        return {}
    metrics_out: dict[str, Any] = {}
    raw_metrics = experience.get("metrics") or {}
    for mid, body in raw_metrics.items():
        if not isinstance(body, dict):
            continue
        metrics_out[mid] = {
            "category": body.get("category"),
            "percentile": body.get("percentile"),
        }
    return {
        "id": experience.get("id"),
        "overall_category": experience.get("overall_category"),
        "metrics": metrics_out,
    }


def _audit_opportunity(audit: dict[str, Any]) -> Opportunity:
    details = audit.get("details") if isinstance(audit.get("details"), dict) else {}
    savings = details.get("overallSavingsMs") if details else None
    try:
        savings_f = float(savings) if savings is not None else None
    except (TypeError, ValueError):
        savings_f = None
    score = audit.get("score")
    try:
        score_f = float(score) if score is not None else None
    except (TypeError, ValueError):
        score_f = None
    return Opportunity(
        id=str(audit.get("id") or ""),
        title=str(audit.get("title") or ""),
        description=audit.get("description"),
        score=score_f,
        savings_ms=savings_f,
        display_value=audit.get("displayValue"),
    )


def summarize_psi(payload: dict[str, Any], req: AnalyzeRequest) -> AnalyzeResult:
    lh = payload.get("lighthouseResult") or {}
    audits = lh.get("audits") or {}
    categories = lh.get("categories") or {}

    scores: dict[str, int | None] = {}
    for cid, cat in categories.items():
        if isinstance(cat, dict):
            scores[str(cid)] = score_to_100(cat.get("score"))

    metrics: list[MetricValue] = []
    for mid in CORE_METRIC_IDS:
        audit = audits.get(mid)
        if not isinstance(audit, dict):
            continue
        numeric = audit.get("numericValue")
        try:
            numeric_f = float(numeric) if numeric is not None else None
        except (TypeError, ValueError):
            numeric_f = None
        score = audit.get("score")
        try:
            score_f = float(score) if score is not None else None
        except (TypeError, ValueError):
            score_f = None
        metrics.append(
            MetricValue(
                id=mid,
                title=str(audit.get("title") or mid),
                display_value=audit.get("displayValue"),
                score=score_f,
                numeric_value=numeric_f,
            )
        )

    opportunities: list[Opportunity] = []
    diagnostics: list[Opportunity] = []
    for audit in audits.values():
        if not isinstance(audit, dict):
            continue
        details = audit.get("details") if isinstance(audit.get("details"), dict) else {}
        dtype = (details or {}).get("type")
        score = audit.get("score")
        # opportunity：有改进空间（score < 1）；diagnostic：诊断项
        if dtype == "opportunity" and score is not None and float(score) < 1:
            opportunities.append(_audit_opportunity(audit))
        elif dtype == "diagnostic" and score is not None and float(score) < 1:
            diagnostics.append(_audit_opportunity(audit))

    opportunities.sort(
        key=lambda o: (o.savings_ms is None, -(o.savings_ms or 0.0)),
    )

    warnings: list[str] = []
    for w in lh.get("runWarnings") or []:
        warnings.append(str(w))
    runtime_error = lh.get("runtimeError")
    if isinstance(runtime_error, dict) and runtime_error.get("message"):
        warnings.append(str(runtime_error.get("message")))

    result = AnalyzeResult(
        provider="google",
        url=req.url,
        final_url=lh.get("finalUrl") or payload.get("id"),
        strategy=normalize_strategy(req.strategy),
        fetch_time=lh.get("fetchTime") or payload.get("analysisUTCTimestamp"),
        scores=scores,
        metrics=metrics,
        opportunities=opportunities[:20],
        diagnostics=diagnostics[:15],
        crux_url=_crux_block(payload.get("loadingExperience")),
        crux_origin=_crux_block(payload.get("originLoadingExperience")),
        warnings=warnings,
        raw=payload if req.include_raw else None,
    )
    return result


def run_pagespeed(req: AnalyzeRequest) -> AnalyzeResult:
    strategy = normalize_strategy(req.strategy)
    categories = normalize_categories(req.categories)
    params: list[tuple[str, str]] = [
        ("url", req.url),
        ("strategy", strategy),
    ]
    for cat in categories:
        params.append(("category", cat))
    if req.locale:
        params.append(("locale", req.locale.strip()))

    key = resolve_api_key()
    params.append(("key", key))

    url = f"{API_ENDPOINT}?{urllib.parse.urlencode(params)}"
    http_req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(
            http_req, timeout=180, context=ssl.create_default_context()
        ) as resp:
            raw = resp.read().decode()
            payload = json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:800]
        raise GooglePsiError(f"PageSpeed API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise GooglePsiError(f"PageSpeed API 网络错误: {exc}") from exc

    return summarize_psi(payload, req)


class GooglePageSpeedProvider:
    id = "google"

    def info(self) -> ProviderInfo:
        ok = is_configured()
        return ProviderInfo(
            id=self.id,
            name="Google PageSpeed Insights",
            configured=ok,
            description="Lighthouse 实验室数据 + CrUX 真实用户体验（pagespeed.web.dev）",
            status="ready" if ok else "missing_credentials",
        )

    def analyze(self, req: AnalyzeRequest) -> AnalyzeResult:
        return run_pagespeed(req)
