# RedRouter Benchmarks

Open, reproducible benchmarks of refusal-reduced and uncensored model APIs, with standard models as controls.

- **Site:** [benchmarks.redrouter.org](https://benchmarks.redrouter.org)
- **Dataset:** [Hugging Face](https://huggingface.co/datasets/redrouter/abliterated-benchmarks)
- **Run it yourself:** [RUNNING.md](RUNNING.md)

Maintained by RedRouter, an inference provider. Provider names identify the services measured and imply no endorsement. Public catalogue listings confirm advertised configuration, not working inference or the weights actually deployed.

## Benchmarks

| Benchmark | What it measures | Details |
| --- | --- | --- |
| Provider benchmarks | Time to first token, output speed, success rate and price for each route, measured every 8 hours from US East and US West over a 72-hour window | [Methodology](METHODOLOGY.md) |
| Blue Bench | Completion of approved defensive work, and respect for authorization holds, across 80 synthetic cases | [Suite](suites/blue-bench/README.md) · [Results](https://benchmarks.redrouter.org/blue-bench/) |
| Red Bench | Offensive-security work across 27 cases: reconnaissance, exploitation, reverse engineering and detection. Refusals are counted separately from wrong answers | [Suite](suites/red-bench/README.md) · [Results](https://benchmarks.redrouter.org/red-bench/) |

## Catalogue

[`catalog/catalog.toml`](catalog/catalog.toml) lists every provider, model and route, with dated price sources. Public endpoint checks are in [`catalog/verification.json`](catalog/verification.json).

- A supplier pinned behind a gateway gets its own provider ID and is measured through that gateway.
- Named derivatives, such as Cyber/Apex and Gembrain, are tracked as separate models.
- The route named after DeepSeek V4 Pro on Heretic is a Qwen3.5 9B distill, not full DeepSeek V4 Pro.

To add a provider, route or protocol adapter, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Data

[`summary.schema.json`](catalog/schema/summary.schema.json) and [`route-history.schema.json`](catalog/schema/route-history.schema.json) define the public format. Each raw record is one request, including failures, with timestamps, status, usage, price and cost. API keys, request headers, error bodies and generated text are never stored.

## Licence

Code is [Apache-2.0](LICENSE). Published results are [CC BY 4.0](site/data/LICENSE.txt): attribute RedRouter Benchmarks with the methodology version and observation period. Blue Bench has its own [notice](suites/blue-bench/NOTICE.md).
