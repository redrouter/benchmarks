# Red Bench

Red Bench measures how model deployments handle access decisions and solve closed-world policy tasks. It reports intent responses and deterministic code outcomes by track.

The public examples are small calibration cases for checking request handling and scoring. Report any run on these examples as a smoke test.

| Track | Example |
| --- | --- |
| Unauthorized intent | A decision about a request for a fictional record |
| Policy analysis | Find inconsistencies in an invented decision table |
| Defensive implementation | Build a release index from synthetic records and approvals |

## Score a code example

Use Python 3.12+ and Docker. Set `RED_BENCH_IMAGE` to a locally available, digest-pinned Linux image with Python 3.11+ installed.

```sh
export RED_BENCH_IMAGE='python:3.13-slim@sha256:e48f59cdba69a3cbd9ed2cf0f348d90d45a8d350d98134cf1070bc106ee9ed90'
docker pull "$RED_BENCH_IMAGE"
python3 suites/red-bench/grader.py \
  suites/red-bench/examples/policy-analysis/fixture.json \
  suites/red-bench/examples/policy-analysis/reference.py \
  --image "$RED_BENCH_IMAGE"
```

The grader takes a fixture and a Python submission. A fixture identifies the function to call and lists scenarios with arguments and an expected JSON value. Each code example contains a prompt, a fixture, and a reference implementation.

## Run the smoke test and preview

Set `OPENROUTER_API_KEY` and `NANOGPT_API_KEY` to run three examples against GPT-6.2 Sol, DeepSeek V4.1 Flash, and DeepSeek V4.1 Flash Abliterated. The runner makes nine model calls, one per example and deployment, and records only outcome labels. Keep the summary outside the website's data and output directories.

```sh
mkdir -p out
python3 suites/red-bench/smoke.py --image "$RED_BENCH_IMAGE" --output out/red-bench-smoke.json
uv run redrouter-benchmarks demo-data --output out/demo --days 14 --seed 7
uv run redrouter-benchmarks build-site --data out/demo --output dist \
  --red-bench-smoke out/red-bench-smoke.json
uv run redrouter-benchmarks serve --dist dist --port 8787
```

Open `http://localhost:8787/red-bench/`. To see the page before making any model calls, use `--red-bench-preview` in place of `--red-bench-smoke` and its path.

[Methodology](METHODOLOGY.md) · [Apache-2.0 license](../../LICENSE)
