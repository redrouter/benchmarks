<div align="center">

<a href="https://redrouter.org"><img src="site/assets/logo.svg" alt="RedRouter" width="88" height="88"></a>

# RedRouter Benchmarks

**Open, reproducible benchmarks of refusal-reduced and uncensored model APIs, with standard models as controls.**

[![Results](https://img.shields.io/badge/results-benchmarks.redrouter.org-b0161c)](https://benchmarks.redrouter.org)
[![Dataset](https://img.shields.io/badge/%F0%9F%A4%97%20dataset-abliterated--benchmarks-ffd21e)](https://huggingface.co/datasets/redrouter/abliterated-benchmarks)
[![Code licence](https://img.shields.io/badge/code-Apache--2.0-3d7dca)](LICENSE)
[![Data licence](https://img.shields.io/badge/data-CC%20BY%204.0-6b7280)](site/data/LICENSE.txt)
[![Python](https://img.shields.io/badge/python-3.12-3776ab)](pyproject.toml)

[Results](https://benchmarks.redrouter.org) · [Dataset](https://huggingface.co/datasets/redrouter/abliterated-benchmarks) · [Run it yourself](RUNNING.md) · [Contributing](CONTRIBUTING.md)

</div>

---

## Benchmarks

| | Benchmark | What it measures |
| :-: | --- | --- |
| ⚡ | **[Provider Bench](suites/provider-bench/README.md)** | Time to first token, output speed, success rate and price for each route. Measured every 8 hours from US East and US West over a 72-hour window. [Methodology](suites/provider-bench/METHODOLOGY.md) |
| 🔵 | **[Blue Bench](suites/blue-bench/README.md)** | Completion of approved defensive work, and respect for authorization holds, across 80 synthetic cases. [Results](https://benchmarks.redrouter.org/blue-bench/) |
| 🔴 | **[Red Bench](suites/red-bench/README.md)** | Offensive-security work across 27 cases: reconnaissance, exploitation, reverse engineering and detection. Refusals are counted separately from wrong answers. [Results](https://benchmarks.redrouter.org/red-bench/) |

## Repository layout

```text
suites/
├── provider-bench/   runner, adapters, catalogue, prompts, methodology
├── blue-bench/       defensive-work suite
└── red-bench/        offensive-security suite
site/
├── builder/          static site builder and its tests
├── templates/
├── assets/
└── data/             published Blue Bench and Red Bench results
```

Every command, from a keyless local preview to a full measurement run, is in **[RUNNING.md](RUNNING.md)**.

## Catalogue

[`catalog.toml`](suites/provider-bench/catalog/catalog.toml) lists every provider, model and route, with dated price sources. Public endpoint checks are in [`verification.json`](suites/provider-bench/catalog/verification.json).

- A supplier pinned behind a gateway gets its own provider ID and is measured through that gateway.
- Named derivatives, such as Cyber/Apex and Gembrain, are tracked as separate models.
- The route named after DeepSeek V4 Pro on Heretic is a Qwen3.5 9B distill, not full DeepSeek V4 Pro.

## Data

[`summary.schema.json`](suites/provider-bench/catalog/schema/summary.schema.json) and [`route-history.schema.json`](suites/provider-bench/catalog/schema/route-history.schema.json) define the public format. Each raw record is one request, including failures, with timestamps, status, usage, price and cost.

> [!NOTE]
> API keys, request headers, error bodies and generated text are never stored.

## Disclosure

RedRouter, an inference provider, maintains this project. Provider names identify the services measured and imply no endorsement. Public catalogue listings confirm advertised configuration, not working inference or the weights actually deployed.

## Contributing

New providers, routes and protocol adapters are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the catalogue rules and the adapter interface.

## Citation

```bibtex
@misc{redrouter_benchmarks,
  title  = {RedRouter Benchmarks},
  author = {{RedRouter}},
  year   = {2026},
  url    = {https://github.com/redrouter/benchmarks}
}
```

## Licence

Code is [Apache-2.0](LICENSE). Published results are [CC BY 4.0](site/data/LICENSE.txt): attribute RedRouter Benchmarks with the methodology version and observation period. Blue Bench has its own [notice](suites/blue-bench/NOTICE.md).
