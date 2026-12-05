# Project 9 — extensible WP3 experiment pipeline

This directory is the active experiment pipeline for
[*Distinct Elements in Streams: An Algorithm for the (Text) Book*](https://arxiv.org/abs/2301.10191),
using the corrected arXiv v2 algorithm. It is based on
[`Trle13/project9-wp3`](https://github.com/Trle13/project9-wp3) commit
`d8722af180499f0a6f99624043965213a5d4962c`.

The pipeline keeps estimator implementations behind a small shared interface,
holds each input stream fixed while varying only estimator randomness, and
writes one resumable CSV row per run. See [BASELINE_CONTRACT.md](BASELINE_CONTRACT.md)
before adding HLL, KMV, or another baseline.

## Setup

Python 3.10 or newer is required. The combined repository owns one virtual
environment at `../.venv`; see the [root README](../README.md) for the complete
setup. From the repository root, run:

```bash
make setup
make test
```

Activate `../.venv` before running the module commands below directly from this
directory. Generated `results/`, `figures/`, local datasets, virtual
environments, and caches are ignored by Git.

## Experiment coverage

Harness keys differ from the report numbering for historical reasons.

| Key | Report | Configs | Runs | Purpose |
|---|---|---:|---:|---|
| E1 | E1 | 18 | 36,000 | CVM accuracy over three streams, three epsilon values, and two delta values |
| E1m | E1 | 3 | 600 | CVM space and time against stream length m (S2, m = 10^4, 10^5, 10^6) |
| E2 | E2 | 27 | 54,000 | Threshold sensitivity over three streams and nine scale factors |
| E3a | E3a | 90 | 180,000 | CVM, HLL, KMV at equal logical budgets 64 B to 32 KiB |
| E3b | E3b | 33 | 66,000 | HLL and KMV configured from their formulas for the E1 targets |
| E5 | E4 | 8 | 16,000 | CVM on four orderings of the same multiset at two threshold scales |
| E5b | E4 | 8 | 16,000 | HLL and KMV on the same four orderings at B = 1 KiB |
| Real | E5 | 24 | 48,000 | E1 targets and two E3a budgets on two real web logs |

The synthetic stream module also provides a heavy-repeat workload used by the
tests. `streams.real` loads one whitespace-separated field per line of a
(possibly gzipped) log; the harness uses it for the `log` stream kind. The
estimator registry includes exact, HyperLogLog (HLL), and K-Minimum Values
(KMV) baselines; their common logical-memory contract is documented in
[BASELINE_CONTRACT.md](BASELINE_CONTRACT.md).

### Real-stream data

The `Real` experiment reads two public HTTP logs from the
[Internet Traffic Archive](https://ita.ee.lbl.gov/html/traces.html). They are
not committed; download them into `data/` first:

```bash
mkdir -p data
curl -L -o data/NASA_access_log_Jul95.gz https://ita.ee.lbl.gov/traces/NASA_access_log_Jul95.gz
curl -L -o data/clarknet_access_log_Aug28.gz https://ita.ee.lbl.gov/traces/clarknet_access_log_Aug28.gz
```

The stream is the client-host field of the first 10^6 requests of each log.
The SHA-256 digests of the files used for the report are recorded in
`results/real.manifest.json`.

Each configuration fixes `stream_seed` and varies estimator seeds `0` through
`n_seeds - 1`. Re-running a command skips `(config_id, seed)` pairs already in
its CSV.

## Run experiments

Run all currently configured experiments:

```bash
python -m experiments.run_all
```

Run one or more experiments, optionally limiting the worker processes:

```bash
python -m experiments.run_all E1
python -m experiments.run_all E2 E5 --processes 6
```

All experiments together contain 211 configurations and 416,600 estimator
runs. On a 16-thread Intel Core i5-14400F, E1, E1m, E2 and E5 together took
about 4 minutes with 6 workers; the hash-based experiments (E3a, E3b, E5b,
Real) are much slower because every item is hashed with BLAKE2b.

Raw measurements are written to `results/<key>.csv` (lower case). Explicit
estimator failures remain in the CSV with an empty numeric estimate. Each
invocation also appends a record to `results/<key>.manifest.json` with the
CPU, RAM, operating system, Python and library versions, worker count, wall
time, Git commit, and the SHA-256 of any real-log input, so that timings can
be traced to the machine that produced them.

## Report tables and figures

```bash
python -m experiments.report_artifacts
```

regenerates every table and figure of the report's results section in
`../distinct-elements-report/tables/` and `../distinct-elements-report/figures/`
from the raw CSVs.

## Analyze local results

```bash
python -m experiments.analyze
```

For every available raw CSV, this writes a descriptive Markdown summary under
`results/` and a figure under `figures/`. The analyzer reports observed errors
and configured targets; interpretation belongs in the later centralized
report.

## Baseline smoke benchmark

Run the local benchmark against the same estimator classes used by the harness:

```bash
python -m experiments.benchmark_baselines --m 100000 --distinct 10000 --b 10 --k 1024 --trials 10 > results/baseline_benchmark.csv
```

The CSV reports update and query timings plus Python traced peak allocation.
It excludes stream generation from the allocation measurement and is a local
smoke benchmark, not an official experiment artifact.

## Live replay

```bash
python -m streams.replay --rate 200000 --seconds 15
```

The replay feeds a synthetic Zipf stream at the requested rate and prints the
current CVM and exact estimates. It is a demonstration, not an authoritative
benchmark.

## Layout

```text
estimators/   shared interface; CVM, exact, HLL, and KMV estimators
experiments/  registry, configurations, resumable harness, analysis, benchmarks
streams/      synthetic streams, real-log loader, replay demo
tests/        estimator, sketch, stream, contract, and harness tests
```

The previous local implementation is preserved at
`../../archived-distinct-element-counting-code/` for reference only.
