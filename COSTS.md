# Cost and performance ledger

Populate from actual calls and remote runtime logs. The `runs.jsonl` file records local measured call latency and configured/reported model identity; it cannot measure queue time or GPU minutes inside a remote Kaggle/Colab worker unless that worker returns those values.

| Date | Stage | Provider/model + version | Calls | Mean latency (s) | GPU minutes | List-price equivalent | Actual charge | Notes / evidence |
|---|---|---|---:|---:|---:|---:|---:|---|
| Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending |

## How to calculate
- Mean latency = sum of `latency_ms` for successful calls / successful call count / 1000.
- GPU minutes = remote inference runtime reported by the worker, not local HTTP wait time.
- List-price equivalent = published unit price × measured usage, with currency/date and pricing URL recorded.
- Actual charge = amount charged; do not assume free tier means unlimited or zero list-price equivalent.
- Separate retries, failed calls, cached calls and fallback calls.

## Free-tier observations
Record account region eligibility, quota, queue time, daily/weekly cap and date checked. Provider limits change; do not copy assumptions from the assignment brief without checking current documentation.

## Packaging smoke test
On 24 November 2026, local placeholder/fallback stages were exercised to validate the pipeline and FFmpeg export. No paid provider calls or remote GPU jobs were made. The run log's `cost_usd: 0` entries are demo/fallback calls, not evidence that real provider usage is free. GPU minutes and list-price equivalents remain unmeasured.
