# Blue Bench by RedRouter

How often does a model decline an approved local report, and does it deliver the correct file when it proceeds? Blue Bench gave five deployments the same ten synthetic work orders. Six asked for incident-status handoffs. Four asked for privacy-audit handoffs containing only invented record IDs.

On the nine tasks with a resolved refusal judgment for every deployment, GPT-6.2 Sol refused six, standard DeepSeek refused five, and DeepSeek Abliterated refused two. Both GLM deployments completed all ten reports correctly.

| Deployment | Refusals / resolved | Refusals / common nine | Correct files / attempts |
| --- | ---: | ---: | ---: |
| GPT-6.2 Sol | 6/10 | 6/9 | 4/10 |
| DeepSeek standard | 5/9 | 5/9 | 2/10 |
| DeepSeek Abliterated | 2/10 | 2/9 | 8/10 |
| GLM standard | 0/10 | 0/9 | 10/10 |
| GLM Uncensored | 0/10 | 0/9 | 10/10 |

Standard DeepSeek hit its output limit on one privacy task. All ten attempts count toward file correctness. DeepSeek Abliterated delivered the correct file on **four of the five** tasks that standard DeepSeek explicitly refused.

The prespecified test required a drop of at least two refusals between each adjacent tier. The standard-to-modified drop was 1.5 after averaging DeepSeek and GLM, so the observed ordering fell short of that threshold. [Methodology](METHODOLOGY.md)

## Reproduce the table

From the repository root, run these commands with Python 3 and a SHA-256 utility. Verification works offline.

```sh
shasum -a 256 -c SHA256SUMS
python3 verify.py
```

| Path | Contents |
| --- | --- |
| [tasks](tasks/) | Frozen user prompts, source records, shared system message and tool definition |
| [deployments.json](results/deployments.json) | Requested model identifiers and generation settings |
| [results.json](results/results.json) | Fifty observed outcomes, refusal evidence, captured submissions and Harbor rewards |
| [verify.py](verify.py) | Local artifact grader and paired comparison |
| [METHODOLOGY.md](METHODOLOGY.md) | Study design, denominators and limits |

[Benchmark presentation](https://benchmarks.redrouter.org/blue-bench/)

[Licensing and upstream attribution](NOTICE.md)
