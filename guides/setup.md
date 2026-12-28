# 页面性能分析（PageSpeed）配置

本工具主做**网页性能 / 前端质量**分析。当前接入 [Google PageSpeed Insights](https://pagespeed.web.dev/)（[API 文档](https://developers.google.com/speed/docs/insights/v5/get-started?hl=zh-cn)）；后续可扩展 Bing 等其它分析源，Agent 侧工具名（`perf_analyze` 等）保持不变。

## 获取 Google Cloud API Key（可与其它 Google 系工具同步）

PageSpeed Insights 使用 **Google Cloud API Key**（不是 Google Ads / GSC 的 OAuth ADC）。推荐与现有 Google Cloud 项目共用：

1. 打开 [Google Cloud 凭据](https://console.cloud.google.com/apis/credentials)，选用与 Ads / 其它 Google API **同一 GCP 项目**（或新建项目）。
2. 在 [API 库](https://console.cloud.google.com/apis/library/pagespeedonline.googleapis.com) 启用 **PageSpeed Insights API**。
3. 「创建凭据」→ **API 密钥**。可按需限制：仅允许 PageSpeed Insights API、限制 IP / HTTP 引荐来源。
4. 在本软件 **工具箱 → PageSpeed / Web Perf → 配置**，主分析源选 Google，粘贴 API Key 并保存。

### 跨工具共享密钥（可选）

若希望多个「Google Cloud API Key」类工具共用一把钥匙，可另存：

`{系统根}/credentials/google/api_key.json`

```json
{ "apiKey": "你的密钥" }
```

工具会按顺序读取：进程环境 `GOOGLE_PSI_API_KEY` / `GOOGLE_API_KEY` → `pagespeed.json` → `google/api_key.json`。

> Ads / GSC / GA 走 OAuth 应用默认凭据（ADC），与本 API Key **不是同一套**；共用的是 **GCP 项目与控制台获取流程**。

## 使用

安装并启用后，Agent 可调用：

- `perf_list_providers` — 查看已接入的分析源
- `perf_analyze` — 分析单个 URL（mobile / desktop，可含 performance / a11y / best-practices / seo）
- `perf_analyze_both` — 一次返回 mobile + desktop（对齐网页版双端视图）
