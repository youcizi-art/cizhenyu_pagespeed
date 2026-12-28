# 页面性能分析（PageSpeed）配置

本工具是**协议工具**，通过 Deploy 通用 `auth.provider=google-ads` **沿用 Google Ads 共用 ADC**，用 OAuth Bearer 调用 PageSpeed Insights。

**不需要**在 Cloud Console 创建或粘贴 API Key。

## 步骤

1. 完成工具箱中的 **Google Ads** 授权（产出共用 `ads_adc.json`）。
2. 安装并打开本工具 → 配置 → 点 **「一键就绪（沿用 Ads）」**。  
   Deploy 会启用 PageSpeed Insights API，并写入本工具 `verified` 状态。
3. 若提示 scope 不足：点 **「补授权」**（会带上 `openid` 等所需范围），浏览器完成后再点「完成授权」。
4. 启用 Agent 后即可调用 `perf_analyze` / `perf_analyze_both`。

## Agent 工具

| 工具 | 说明 |
|------|------|
| `perf_list_providers` | provider + ADC 状态 |
| `perf_analyze` | 分析单个 URL |
| `perf_analyze_both` | mobile + desktop |
