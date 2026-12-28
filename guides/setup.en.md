# PageSpeed / Web Perf setup

This tool focuses on **web performance and frontend quality**. It currently uses [Google PageSpeed Insights](https://pagespeed.web.dev/) ([API docs](https://developers.google.com/speed/docs/insights/v5/get-started)); more providers (e.g. Bing) can be added later without renaming Agent tools (`perf_analyze`, etc.).

## Get a Google Cloud API Key (aligned with other Google tools)

PageSpeed Insights needs a **Google Cloud API Key** (not the Ads / GSC OAuth ADC). Prefer the same GCP project you already use:

1. Open [Google Cloud Credentials](https://console.cloud.google.com/apis/credentials) in the **same GCP project** as your other Google APIs (or create one).
2. Enable **PageSpeed Insights API** in the [API Library](https://console.cloud.google.com/apis/library/pagespeedonline.googleapis.com).
3. Create credentials → **API key**. Optionally restrict it to PageSpeed Insights API and IP / referrer rules.
4. In Deploy → Toolbox → PageSpeed / Web Perf → Configure, choose Google as the primary provider, paste the key, and save.

### Optional shared key

To share one key across Google Cloud API-key tools, also write:

`{systemRoot}/credentials/google/api_key.json`

```json
{ "apiKey": "YOUR_KEY" }
```

Resolution order: env `GOOGLE_PSI_API_KEY` / `GOOGLE_API_KEY` → `pagespeed.json` → `google/api_key.json`.

> Ads / GSC / GA use OAuth ADC — a different credential type. What you reuse here is the **GCP project and Cloud Console workflow**.

## Usage

After install + enable, the Agent can call:

- `perf_list_providers` — list wired providers
- `perf_analyze` — analyze one URL (mobile / desktop; performance / a11y / best-practices / seo)
- `perf_analyze_both` — mobile + desktop in one shot (like the public PageSpeed UI)
