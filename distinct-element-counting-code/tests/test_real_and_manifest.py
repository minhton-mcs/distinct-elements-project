"""Real-log streams through the harness, the E1 m-sweep and real-stream configs, and run manifests."""
import gzip
import json

from experiments import configs
from experiments.manifest import append_manifest
from experiments.run import run_configs, run_one
from streams.real import iter_log, load_log

LOG = ["a.example - - [01/Jul/1995:00:00:01 -0400] \"GET / HTTP/1.0\" 200 1\n",
       "\n",                                             # blank line: skipped, not counted
       "b.example - - [01/Jul/1995:00:00:01 -0400] \"GET /x HTTP/1.0\" 200 1\n",
       "a.example - - [01/Jul/1995:00:00:01 -0400] \"GET /y HTTP/1.0\" 200 1\n",
       "c.example - - [01/Jul/1995:00:00:01 -0400] \"GET /z HTTP/1.0\" 200 1\n"]


def write_log(tmp_path, gz=True):
    path = tmp_path / ("access.log.gz" if gz else "access.log")
    opener = gzip.open if gz else open
    with opener(path, "wt", encoding="latin-1") as f:
        f.writelines(LOG)
    return str(path)


def test_limit_counts_items_not_lines(tmp_path):
    path = write_log(tmp_path)
    assert list(iter_log(path, limit=3)) == ["a.example", "b.example", "a.example"]
    assert load_log(path, limit=3) == (["a.example", "b.example", "a.example"], 2)
    assert load_log(path) == (["a.example", "b.example", "a.example", "c.example"], 3)
    assert list(iter_log(path, limit=0)) == []


def test_plain_log_and_other_field(tmp_path):
    path = write_log(tmp_path, gz=False)
    assert list(iter_log(path, field=6, limit=2)) == ["/", "/x"]


def log_cfg(path, estimator, est_params, m=4, budget=None):
    c = {"experiment": "test", "estimator": estimator, "est_params": est_params, "stream": "log",
         "stream_params": {"path": path, "field": 0}, "m": m, "stream_seed": 0, "n_seeds": 2}
    if budget is not None:
        c["memory_budget_bytes"] = budget
    return c


def test_log_stream_runs_through_harness(tmp_path):
    path = write_log(tmp_path)
    exact = run_one(log_cfg(path, "exact", {}), 0)
    assert exact["true_count"] == 3 and exact["rel_error"] == 0
    cvm = run_one(log_cfg(path, "cvm", {"eps": 0.5, "delta": 0.1}), 1)
    assert cvm["halvings"] == 0 and float(cvm["estimate"]) == 3    # F0 below threshold: exact


def test_new_experiment_sizes():
    assert len(configs.e1_msweep()) == 3
    assert [c["m"] for c in configs.e1_msweep()] == [10 ** 4, 10 ** 5, 10 ** 6]
    assert all(c["n_seeds"] == 200 for c in configs.e1_msweep())
    real = configs.real_streams()
    assert len(real) == 2 * (6 + 3 * len(configs.REAL_BUDGETS)) == 24
    assert len({json.dumps(c, sort_keys=True) for c in real}) == len(real)


def test_real_budget_configs_fit_their_budget():
    from experiments.registry import ESTIMATORS
    for c in configs.real_streams():
        if "memory_budget_bytes" in c:
            est = ESTIMATORS[c["estimator"]](seed=0, m=c["m"], **c["est_params"])
            assert est.memory_bytes() <= c["memory_budget_bytes"]


def test_manifest_records_machine_and_data(tmp_path):
    path = write_log(tmp_path)
    csv_path = str(tmp_path / "x.csv")
    cfgs = [log_cfg(path, "exact", {})]
    run_configs(cfgs, csv_path, processes=1, verbose=False)
    append_manifest(csv_path, "X", cfgs, 1, 0.0, 2.5)
    append_manifest(csv_path, "X", cfgs, 1, 3.0, 4.0)
    records = json.load(open(tmp_path / "x.manifest.json"))
    assert len(records) == 2
    r = records[0]
    assert r["wall_seconds"] == 2.5 and r["runs"] == 2 and r["processes"] == 1
    assert r["machine"]["python"] and r["machine"]["logical_cpus"]
    assert len(r["data"][path]["sha256"]) == 64
