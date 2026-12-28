# cizhenyu_pagespeed

网页性能 / 前端质量分析 MCP，供 [磁帧鱼 Deploy](https://github.com/youcizi-art) 工具箱安装。

- 产品参考：[PageSpeed Insights](https://pagespeed.web.dev/)
- API：[PageSpeed Insights API v5](https://developers.google.com/speed/docs/insights/v5/get-started)

Google PSI 是第一个 provider；目录 `providers/` 可继续接入 Bing 等其它分析 API。MCP 工具名保持 `perf_*`，不随 provider 变化。

## Secrets

**不要**把 API Key 写进仓库。

Deploy 注入：

- `PAGESPEED_PROVIDER`（默认 `google`）
- `GOOGLE_PSI_API_KEY` / `GOOGLE_API_KEY`
- `CIZHENYU_AUTH_DIR` → `pagespeed.json`（`googleApiKey`）或共享 `google/api_key.json`

## MCP tools

| Tool | 说明 |
|------|------|
| `perf_list_providers` | 已接入的分析源 |
| `perf_analyze` | 分析 URL（strategy / categories / provider） |
| `perf_analyze_both` | mobile + desktop |

## Run

```bash
python server.py
```

本地试跑（需已配置密钥）：

```bash
# PowerShell
$env:GOOGLE_PSI_API_KEY="YOUR_KEY"
@"
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
"@ | python server.py
```

## Install into Deploy

1. 将本仓库推到 GitHub（Manifest 中 `source.github`）。
2. 打开 Deploy（`cizhenyu_deploy`）→ **运营 → 工具箱 → 添加工具**，填入仓库地址（或本地 ZIP）。
3. 配置 Google Cloud API Key → 启用工具 → 注入 Agent MCP。

开发只改 `F:\cizhenyu\scripts\pagespeed\`（源码仓）；安装副本在 `{systemRoot}/scripts/pagespeed/`，勿在安装目录改源码。
