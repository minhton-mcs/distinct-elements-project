"""Experiment definitions.

Harness names differ from the report: harness E5 (stream order) is report E4, and
E5b (e5_baselines) is its HyperLogLog/KMV part. E3a/E3b are report E3, E1m is the
E1 m-sweep, and Real (real_streams) is report E5 on two public web logs.
Run them with the run_all keys, e.g. ``python -m experiments.run_all E3a E3b E5b``.
"""
from estimators.hyperloglog import hll_b_for_rse
from estimators.kmv import kmv_k_chebyshev, kmv_k_for_rse

M = 10 ** 5
SEEDS = 2000
STREAMS = {  # name -> (kind, params)
    "S1 uniform": ("uniform", {"n_values": M}),
    "S2 all-distinct": ("all_distinct", {}),
    "S3 Zipf s=1.1": ("zipf", {"s": 1.1, "n_values": 10 * M}),
}


EPS = (0.2, 0.3, 0.5)


def e1():
    """E1: does CVM meet (eps, delta)?  3 streams x eps {0.2,0.3,0.5} x delta {0.01,0.1}."""
    return [{"experiment": "E1", "estimator": "cvm", "est_params": {"eps": e, "delta": d},
             "stream": kind, "stream_params": sp, "m": M, "stream_seed": 0, "n_seeds": SEEDS}
            for kind, sp in STREAMS.values() for e in EPS for d in (0.01, 0.1)]


E1M_LENGTHS = (10 ** 4, 10 ** 5, 10 ** 6)


def e1_msweep():
    """E1 m-sweep: space and time against m.  S2 (F0 = m) at eps=0.2, delta=0.1, 200 seeds each."""
    return [{"experiment": "E1m", "estimator": "cvm", "est_params": {"eps": 0.2, "delta": 0.1},
             "stream": "all_distinct", "stream_params": {}, "m": m, "stream_seed": 0, "n_seeds": 200}
            for m in E1M_LENGTHS]


E2_SCALES = [1, 1 / 2, 1 / 4, 1 / 8, 1 / 16, 1 / 32, 1 / 64, 1 / 128, 1 / 256]


def e2():
    """E2: how conservative is the threshold?  eps=0.2, delta=0.1, threshold x c."""
    return [{"experiment": "E2", "estimator": "cvm", "est_params": {"eps": 0.2, "delta": 0.1, "thresh_scale": c},
             "stream": kind, "stream_params": sp, "m": M, "stream_seed": 0, "n_seeds": SEEDS}
            for kind, sp in STREAMS.values() for c in E2_SCALES]


E5_ORDERS = ["random", "sorted", "bursts", "new_last"]


def e5():
    """E5: does the order of the stream matter?  S3's items in 4 orders, full and 1/16 threshold."""
    return [{"experiment": "E5", "estimator": "cvm", "est_params": {"eps": 0.2, "delta": 0.1, "thresh_scale": c},
             "stream": "reordered", "stream_params": {"base": "zipf", "s": 1.1, "n_values": 10 * M, "order": o},
             "m": M, "stream_seed": 0, "n_seeds": SEEDS}
            for c in (1, 1 / 16) for o in E5_ORDERS]


E3_BUDGETS = [2 ** j for j in range(6, 16)]     # 64 B .. 32 KiB


def e3a():
    """E3a: equal memory.  CVM thresh = B/8, HLL r = B (6-bit registers, 3B/4 bytes), KMV k = B/8."""
    def params(est, b):
        return {"cvm": {"thresh": b // 8}, "hll": {"b": b.bit_length() - 1}, "kmv": {"k": b // 8}}[est]
    return [{"experiment": "E3a", "estimator": est, "est_params": params(est, b), "memory_budget_bytes": b,
             "stream": kind, "stream_params": sp, "m": M, "stream_seed": 0, "n_seeds": SEEDS}
            for kind, sp in STREAMS.values() for b in E3_BUDGETS for est in ("cvm", "hll", "kmv")]


def e3b():
    """E3b: equal target.  Baselines set from the Section 4 formulas for the E1 (eps, delta) grid;
    the CVM runs for the same targets are those of E1.  The RSE settings depend only on eps,
    and several eps can give the same setting (HLL b = 4 for eps 0.3 and 0.5), so each distinct
    setting runs once; ``eps_targets`` lists the eps it is compared with, each with both deltas."""
    out = []
    for kind, sp in STREAMS.values():
        rse = {}                                     # (estimator, param, value) -> [eps, ...]
        for e in EPS:
            rse.setdefault(("hll", "b", hll_b_for_rse(e)), []).append(e)
            rse.setdefault(("kmv", "k", kmv_k_for_rse(e)), []).append(e)
        settings = [(est, {"eps_targets": targets, "setting": "rse", name: v})
                    for (est, name, v), targets in rse.items()]
        settings += [("kmv", {"eps": e, "delta": d, "setting": "chebyshev", "k": kmv_k_chebyshev(e, d)})
                     for e in EPS for d in (0.01, 0.1)]
        out += [{"experiment": "E3b", "estimator": est, "est_params": p,
                 "stream": kind, "stream_params": sp, "m": M, "stream_seed": 0, "n_seeds": SEEDS}
                for est, p in settings]
    return out


def e5_baselines():
    """Report E4 for the baselines: S3's items in 4 orders, HLL and KMV at B = 1 KiB.
    Their final state depends only on the set of hashes, so estimates must match across orders."""
    return [{"experiment": "E5b", "estimator": est, "est_params": p, "memory_budget_bytes": 1024,
             "stream": "reordered", "stream_params": {"base": "zipf", "s": 1.1, "n_values": 10 * M, "order": o},
             "m": M, "stream_seed": 0, "n_seeds": SEEDS}
            for est, p in (("hll", {"b": 10}), ("kmv", {"k": 128})) for o in E5_ORDERS]


# Report E5: the client-host field of the first 10^6 requests of two public 1995 web-server
# logs from the Internet Traffic Archive (https://ita.ee.lbl.gov/html/traces.html).
# Download them into data/ (see README); they are not committed.
REAL_M = 10 ** 6
REAL_STREAMS = {  # name -> stream_params for the "log" stream kind
    "R1 NASA": {"path": "data/NASA_access_log_Jul95.gz", "field": 0},
    "R2 ClarkNet": {"path": "data/clarknet_access_log_Aug28.gz", "field": 0},
}
REAL_BUDGETS = (1024, 8192)


def real_streams():
    """Report E5: E1 (CVM at the six (eps, delta) targets) and E3a (equal budget, two budgets)
    on each real log."""
    out = []
    for sp in REAL_STREAMS.values():
        out += [{"experiment": "Real", "estimator": "cvm", "est_params": {"eps": e, "delta": d},
                 "stream": "log", "stream_params": sp, "m": REAL_M, "stream_seed": 0, "n_seeds": SEEDS}
                for e in EPS for d in (0.01, 0.1)]
        out += [{"experiment": "Real", "estimator": est, "est_params": p, "memory_budget_bytes": b,
                 "stream": "log", "stream_params": sp, "m": REAL_M, "stream_seed": 0, "n_seeds": SEEDS}
                for b in REAL_BUDGETS
                for est, p in (("cvm", {"thresh": b // 8}), ("hll", {"b": b.bit_length() - 1}),
                               ("kmv", {"k": b // 8}))]
    return out
