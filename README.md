# cizhenyu_pagespeed

网页性能 / 前端质量 MCP，供磁帧鱼 Deploy 工具箱安装。

- 产品参考：[PageSpeed Insights](https://pagespeed.web.dev/)
- 鉴权：Deploy `auth.provider=google-ads` → 共用 Ads ADC → OAuth Bearer  
  **不使用** Cloud API Key 粘贴 / 自动造 Key

## Secrets

不要把密钥写入本仓库。Deploy 注入：

- `GOOGLE_APPLICATION_CREDENTIALS` / `CIZHENYU_GOOGLE_ADC` → `google/ads_adc.json`
- `CIZHENYU_AUTH_DIR`

## MCP tools

| Tool | 说明 |
|------|------|
| `perf_list_providers` | 分析源 + ADC 状态 |
| `perf_analyze` | 分析 URL |
| `perf_analyze_both` | mobile + desktop |

## Run

```bash
python server.py
```
