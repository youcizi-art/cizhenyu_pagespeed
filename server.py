#!/usr/bin/env python3
"""网页性能分析 MCP（零依赖 stdio JSON-RPC）。

主做页面性能 / 前端质量分析；Google PageSpeed Insights 为第一个 provider，
后续可扩展 Bing 及其它分析 API，MCP 工具名保持稳定。

凭据由磁帧鱼 Deploy 注入：
  - PAGESPEED_PROVIDER / GOOGLE_PSI_API_KEY（及可选 GOOGLE_API_KEY）
  - 或 CIZHENYU_AUTH_DIR/pagespeed.json、google/api_key.json
禁止在代码或仓库中写入密钥。
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from typing import Any

from providers import AnalyzeRequest, analyze, list_providers
from providers.base import VALID_CATEGORIES, VALID_STRATEGIES

SERVER_NAME = "pagespeed"
SERVER_VERSION = "1.0.0"


def perf_list_providers() -> dict[str, Any]:
    items = [asdict(p) for p in list_providers()]
    return {"providers": items, "default": "google"}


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
    """一次返回 mobile + desktop（对齐 pagespeed.web.dev 双端视图）。"""
    mobile = perf_analyze(
        url=url,
        strategy="mobile",
        categories=categories,
        locale=locale,
        provider=provider,
        include_raw=False,
    )
    desktop = perf_analyze(
        url=url,
        strategy="desktop",
        categories=categories,
        locale=locale,
        provider=provider,
        include_raw=False,
    )
    return {"url": url, "mobile": mobile, "desktop": desktop}


TOOLS = {
    "perf_list_providers": {
        "fn": perf_list_providers,
        "desc": "列出已接入的网页性能分析 provider（当前含 Google PageSpeed Insights；后续可扩展）。",
        "schema": {"type": "object", "properties": {}, "required": []},
    },
    "perf_analyze": {
        "fn": perf_analyze,
        "desc": (
            "分析单个 URL 的网页性能与前端质量（默认 Google PageSpeed Insights）。"
            "返回 Lighthouse 分类分数、核心 Web Vitals、优化建议与 CrUX 实地数据摘要。"
            f" strategy: {', '.join(VALID_STRATEGIES)}；"
            f" categories: {', '.join(VALID_CATEGORIES)}。"
        ),
        "schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "要分析的完整 URL"},
                "strategy": {
                    "type": "string",
                    "enum": list(VALID_STRATEGIES),
                    "default": "mobile",
                    "description": "mobile 或 desktop",
                },
                "categories": {
                    "type": "array",
                    "items": {"type": "string", "enum": list(VALID_CATEGORIES)},
                    "description": "Lighthouse 类别；默认四项全开",
                },
                "locale": {
                    "type": "string",
                    "description": "结果本地化语言，如 zh / en",
                },
                "provider": {
                    "type": "string",
                    "description": "分析 provider，默认 google",
                },
                "include_raw": {
                    "type": "boolean",
                    "default": False,
                    "description": "是否附带完整 API 原始 JSON（体积大，默认否）",
                },
            },
            "required": ["url"],
        },
    },
    "perf_analyze_both": {
        "fn": perf_analyze_both,
        "desc": "同时跑 mobile + desktop 性能分析（对齐 PageSpeed Insights 网页双端结果）。",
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
