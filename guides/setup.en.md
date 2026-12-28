# PageSpeed / Web Perf setup

This is a **protocol tool**. It reuses the **Google Ads shared ADC** via Deploy `auth.provider=google-ads` and calls PageSpeed Insights with an OAuth Bearer token.

You do **not** create or paste a Cloud API Key.

## Steps

1. Finish **Google Ads** authorization in the toolbox (shared `ads_adc.json`).
2. Open this tool → Configure → **One-click ready (reuse Ads)**.  
   Deploy enables the PageSpeed Insights API and marks this tool verified.
3. If scopes are insufficient: **Re-authorize** (includes `openid`), finish in the browser, then confirm.
4. Enable the tool for the Agent and call `perf_analyze` / `perf_analyze_both`.

## Agent tools

| Tool | Purpose |
|------|---------|
| `perf_list_providers` | Providers + ADC status |
| `perf_analyze` | Analyze one URL |
| `perf_analyze_both` | mobile + desktop |
