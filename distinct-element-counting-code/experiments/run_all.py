"""Run the experiments into results/*.csv (resumable: re-running only fills in missing seeds).

    python -m experiments.run_all            # all of them
    python -m experiments.run_all E1         # one experiment
    python -m experiments.run_all E1m --processes 6

Each invocation appends a record of the machine, software and input data to
results/<name>.manifest.json, so the timings in the CSV can be traced to where they ran.
"""
import argparse
import os
import time

from experiments import configs
from experiments.manifest import append_manifest
from experiments.run import run_configs

EXPS = {"E1": configs.e1, "E1m": configs.e1_msweep, "E2": configs.e2, "E3a": configs.e3a,
        "E3b": configs.e3b, "E5": configs.e5, "E5b": configs.e5_baselines, "Real": configs.real_streams}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run experiments into results/*.csv")
    ap.add_argument("names", nargs="*", help=f"experiments to run (default: all of {', '.join(EXPS)})")
    ap.add_argument("--processes", type=int, default=None, help="worker processes (default: all CPUs)")
    args = ap.parse_args()
    unknown = [n for n in args.names if n not in EXPS]
    if unknown:
        ap.error(f"unknown experiment(s) {', '.join(unknown)}; choose from {', '.join(EXPS)}")
    processes = args.processes or os.cpu_count()
    for name in (args.names or EXPS):
        cfgs = EXPS[name]()
        path = f"results/{name.lower()}.csv"
        started = time.time()
        run_configs(cfgs, path, processes=processes)
        append_manifest(path, name, cfgs, processes, started, time.time())
