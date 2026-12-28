#!/usr/bin/env python3
"""网页性能分析 MCP（零依赖 stdio JSON-RPC）。

鉴权：沿用 Google Ads 共用 ADC（Deploy auth.provider=google-ads）。
禁止在仓库写入密钥；不使用 Cloud API Key 粘贴路径。
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from typing import Any

from providers import AnalyzeRequest, analyze, list_providers
from providers.base import VALID_CATEGORIES, VALID_STRATEGIES
from providers.google_psi import adc_path, is_configured

SERVER_NAME = "pagespeed"
SERVER_VERSION = "2.0.0"


def perf_list_providers() -> dict[str, Any]:
    items = [asdict(p) for p in list_providers()]
    adc = None
    try:
        adc = str(adc_path()).replace("\\", "/")
    except Exception:  # noqa: BLE001
        pass
    return {
        "providers": items,
        "default": "google",
        "auth": {
            "provider": "google-ads",
            "adcConfigured": is_configured(),
            "adcPath": adc,
            "hint": "在 Deploy 本工具配置中点「一键就绪」沿用 Ads；scope 不足时补授权。",
        },
    }


def perf_analyze(
    url: str,
    strategy: str = "mobile",
    categories: list[str] | None = None,
    locale: str | None = None,
    provider: str | None = None,
    include_raw: bool = False,
) -> dict[str, Any]:
    req = AnalyzeRequest(
        url=(url or "").strip(),
        strategy=strategy,
        categories=categories,
        locale=locale,
        provider=provider,
        include_raw=bool(include_raw),
    )
    if not req.url:
        raise ValueError("url 不能为空")
    return analyze(req).to_dict()


def perf_analyze_both(
    url: str,
    categories: list[str] | None = None,
    locale: str | None = None,
    provider: str | None = None,
) -> dict[str, Any]:
    mobile = perf_analyze(
        url=url,
        strategy="mobile",
        categories=categories,
        locale=locale,
        provider=provider,
    )
    desktop = perf_analyze(
        url=url,
        strategy="desktop",
        categories=categories,
        locale=locale,
        provider=provider,
    )
    return {"url": url, "mobile": mobile, "desktop": desktop}


TOOLS = {
    "perf_list_providers": {
        "fn": perf_list_providers,
        "desc": "列出网页性能分析 provider，以及 Google Ads ADC 鉴权状态。",
        "schema": {"type": "object", "properties": {}, "required": []},
    },
    "perf_analyze": {
        "fn": perf_analyze,
        "desc": (
            "分析 URL 的网页性能与前端质量（Google PageSpeed Insights，沿用 Ads ADC）。"
            f" strategy: {', '.join(VALID_STRATEGIES)}；"
            f" categories: {', '.join(VALID_CATEGORIES)}。"
        ),
        "schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "strategy": {
                    "type": "string",
                    "enum": list(VALID_STRATEGIES),
                    "default": "mobile",
                },
                "categories": {
                    "type": "array",
                    "items": {"type": "string", "enum": list(VALID_CATEGORIES)},
                },
                "locale": {"type": "string"},
                "provider": {"type": "string"},
                "include_raw": {"type": "boolean", "default": False},
            },
            "required": ["url"],
        },
    },
    "perf_analyze_both": {
        "fn": perf_analyze_both,
        "desc": "同时跑 mobile + desktop 性能分析。",
        "schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "categories": {
                    "type": "array",
                    "items": {"type": "string", "enum": list(VALID_CATEGORIES)},
                },
                "locale": {"type": "string"},
                "provider": {"type": "string"},
            },
            "required": ["url"],
        },
    },
}


def call_tool(name: str, args: dict) -> dict:
    spec = TOOLS.get(name)
    if not spec:
        return {"ok": False, "error": f"unknown tool: {name}"}
    try:
        return {"ok": True, "tool": name, "result": spec["fn"](**args)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "tool": name, "error": f"{type(exc).__name__}: {exc}"}


def _reply(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def serve() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        method, msg_id, params = msg.get("method"), msg.get("id"), (msg.get("params") or {})
        if method == "initialize":
            _reply(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "protocolVersion": params.get("protocolVersion", "2025-06-18"),
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                    },
                }
            )
        elif method in ("notifications/initialized", "initialized"):
            continue
        elif method == "tools/list":
            _reply(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "tools": [
                            {"name": n, "description": s["desc"], "inputSchema": s["schema"]}
                            for n, s in TOOLS.items()
                        ]
                    },
                }
            )
        elif method == "tools/call":
            result = call_tool(params.get("name", ""), params.get("arguments") or {})
            _reply(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "isError": not bool(isinstance(result, dict) and result.get("ok", True)),
                        "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                    },
                }
            )
        elif method == "ping":
            _reply({"jsonrpc": "2.0", "id": msg_id, "result": {}})
        elif msg_id is not None:
            _reply(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {"code": -32601, "message": f"method not found: {method}"},
                }
            )


if __name__ == "__main__":
    serve()
