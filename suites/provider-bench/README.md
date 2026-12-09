# Provider Bench

Measures inference APIs for refusal-reduced and uncensored models: time to first token, output speed, success rate and price for each route. Runs every 24 hours from US East and US West; the site reports a 72-hour window.

| Path | Contents |
| --- | --- |
| [`provider_bench/`](provider_bench) | Runner, protocol adapters, aggregation, demo data, external results and dataset export |
| [`catalog/`](catalog) | Providers, models and routes with dated prices, endpoint checks and JSON schemas |
| [`prompts/`](prompts) | Fixed request prompts, versioned with the methodology |
| [`tests/`](tests) | Tests and recorded stream fixtures |

[Methodology](METHODOLOGY.md) · [Running it](../../RUNNING.md) · [Results](https://benchmarks.redrouter.org)
