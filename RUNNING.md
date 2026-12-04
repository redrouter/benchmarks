# Running the benchmarks

Everything below runs from a checkout with [uv](https://docs.astral.sh/uv/) and Python 3.12. Install once:

```sh
uv sync --locked
```

## Preview the site without keys

```sh
uv run redrouter-benchmarks demo-data --output out/demo --days 14 --seed 7
uv run redrouter-benchmarks build-site --data out/demo --output dist
uv run redrouter-benchmarks serve --dist dist --port 8787
```

Open `http://localhost:8787`. Demo data goes through the real runner and aggregator with a simulated transport and clock. It never contacts providers and is marked `demo: true`.

## Measure providers

Set keys only for the providers you want to measure. Each provider's `api_key_env` in [`suites/provider-bench/catalog/catalog.toml`](suites/provider-bench/catalog/catalog.toml) names its environment variable.

```sh
uv run redrouter-benchmarks run --region us-east-1 --output out/requests
uv run redrouter-benchmarks aggregate --input out/requests --output out/data
uv run redrouter-benchmarks fetch-external --output out/data   # optional: licensed published results
uv run redrouter-benchmarks build-site --data out/data --output dist
```

- Without `--route`, every enabled route with a key runs. Pass `--route <provider>/<model>/<modification>` (repeatable) for a subset.
- `--seed` reproduces request order.
- `--region` is only a label: run from the region you name.

## Export the dataset

```sh
uv run redrouter-benchmarks export-dataset --data out/data --output out/dataset
```

This writes summary and history CSVs with a Hugging Face dataset card. The data directory looks like this:

```text
<data-dir>/summary.json
<data-dir>/summary.csv
<data-dir>/routes/<provider_id>/<model_id>/<modification>.json
<data-dir>/raw/<YYYY-MM-DD>/<region>.jsonl.gz
```

Identical inputs, catalogue and `--now` produce identical output.

## Blue Bench and Red Bench

Each suite has its own runner:

- [Blue Bench runner and scoring](suites/blue-bench/README.md)
- [Red Bench tasks, authoring contract and runner](suites/red-bench/README.md)

The site publishes Red Bench from `site/data/red-bench.json`. Replace that file with a newer merged run to update it.

## Development checks

```sh
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run python suites/provider-bench/tests/validate_data.py out/demo
```
