"""Google PageSpeed Insights API v5 — 沿用 Ads 共用 ADC（OAuth Bearer）。

鉴权：
  1. GOOGLE_APPLICATION_CREDENTIALS / CIZHENYU_GOOGLE_ADC → ads_adc.json
  2. CIZHENYU_AUTH_DIR/google/ads_adc.json
禁止粘贴 / 自动签发 Cloud API Key。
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


def adc_path() -> Path:
    for env_name in ("GOOGLE_APPLICATION_CREDENTIALS", "CIZHENYU_GOOGLE_ADC"):
        raw = os.environ.get(env_name, "").strip()
        if raw and Path(raw).is_file():
            return Path(raw)
    base = _auth_dir()
    if base:
        for name in ("google/ads_adc.json", "google/gsc_adc.json", "google/ga_adc.json"):
            p = base / name
            if p.is_file():
                return p
    raise GooglePsiError(
        "未找到 Google Ads 共用 ADC。请先完成 Google Ads 授权，并在本工具配置中点「一键就绪」。"
    )


def refresh_access_token(path: Path | None = None) -> str:
    adc = json.loads((path or adc_path()).read_text(encoding="utf-8-sig"))
    if adc.get("type") != "authorized_user":
        raise GooglePsiError("ADC 类型不是 authorized_user")
    body = urllib.parse.urlencode(
        {
            "client_id": adc["client_id"],
            "client_secret": adc["client_secret"],
            "refresh_token": adc["refresh_token"],
            "grant_type": "refresh_token",
        }
    ).encode()
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token", data=body, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as resp:
            tok = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise GooglePsiError(f"刷新 access token 失败 HTTP {exc.code}: {detail}") from exc
    access = (tok.get("access_token") or "").strip()
    if not access:
        raise GooglePsiError("token 响应缺少 access_token")
    return access


def is_configured() -> bool:
    try:
        adc_path()
        return True
    except GooglePsiError:
        return False


def _crux_block(experience: dict[str, Any] | None) -> dict[str, Any]:
    if not experience:
        return {}
    metrics_out: dict[str, Any] = {}
    for mid, body in (experience.get("metrics") or {}).items():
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
        try:
            bad = score is not None and float(score) < 1
        except (TypeError, ValueError):
            bad = False
        if dtype == "opportunity" and bad:
            opportunities.append(_audit_opportunity(audit))
        elif dtype == "diagnostic" and bad:
            diagnostics.append(_audit_opportunity(audit))

    opportunities.sort(key=lambda o: (o.savings_ms is None, -(o.savings_ms or 0.0)))

    warnings: list[str] = [str(w) for w in (lh.get("runWarnings") or [])]
    runtime_error = lh.get("runtimeError")
    if isinstance(runtime_error, dict) and runtime_error.get("message"):
        warnings.append(str(runtime_error.get("message")))

    return AnalyzeResult(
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


def run_pagespeed(req: AnalyzeRequest) -> AnalyzeResult:
    strategy = normalize_strategy(req.strategy)
    categories = normalize_categories(req.categories)
    params: list[tuple[str, str]] = [("url", req.url), ("strategy", strategy)]
    for cat in categories:
        params.append(("category", cat))
    if req.locale:
        params.append(("locale", req.locale.strip()))

    token = refresh_access_token()
    url = f"{API_ENDPOINT}?{urllib.parse.urlencode(params)}"
    http_req = urllib.request.Request(
        url,
        method="GET",
        headers={"Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(
            http_req, timeout=180, context=ssl.create_default_context()
        ) as resp:
            raw = resp.read().decode()
            payload = json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:800]
        if exc.code == 403 and "scope" in detail.lower():
            raise GooglePsiError(
                "PageSpeed API 拒绝访问：ADC scope 不足（需要 openid）。"
                "请在本工具配置中点「补授权」，完成后再分析。"
                f" 详情：{detail}"
            ) from exc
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
            description="Lighthouse + CrUX；鉴权沿用 Google Ads 共用 ADC（Bearer）",
            status="ready" if ok else "missing_credentials",
        )

    def analyze(self, req: AnalyzeRequest) -> AnalyzeResult:
        return run_pagespeed(req)
