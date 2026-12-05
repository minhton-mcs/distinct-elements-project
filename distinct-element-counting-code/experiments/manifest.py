"""Run manifests: where, when and with what software and data an experiment ran.

`append_manifest` adds one record per `run_all` invocation to results/<name>.manifest.json
(a JSON list). Timings in a CSV are only comparable between rows whose records name the
same machine and worker count.
"""
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone


def _git(*args):
    try:
        out = subprocess.run(["git", *args], capture_output=True, text=True, timeout=10, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _cpu_name():
    if sys.platform == "win32":
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command",
                                  "(Get-CimInstance Win32_Processor).Name"],
                                 capture_output=True, text=True, timeout=20, check=True)
            return out.stdout.strip() or platform.processor()
        except (OSError, subprocess.SubprocessError):
            return platform.processor()
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


def _ram_bytes():
    try:
        if sys.platform == "win32":
            import ctypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            st = MemoryStatus()
            st.dwLength = ctypes.sizeof(st)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
            return int(st.ullTotalPhys)
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (AttributeError, OSError, ValueError):
        return None


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def machine():
    import numpy
    import pandas
    return {"cpu": _cpu_name(), "logical_cpus": os.cpu_count(), "ram_bytes": _ram_bytes(),
            "os": platform.platform(), "python": sys.version.split()[0],
            "python_implementation": platform.python_implementation(),
            "numpy": numpy.__version__, "pandas": pandas.__version__}


def append_manifest(csv_path, name, configs, processes, started, finished):
    """Append one record for this invocation to <csv without .csv>.manifest.json."""
    data_files = sorted({c["stream_params"]["path"] for c in configs if c["stream"] == "log"})
    record = {
        "experiment": name,
        "started_utc": datetime.fromtimestamp(started, timezone.utc).isoformat(timespec="seconds"),
        "finished_utc": datetime.fromtimestamp(finished, timezone.utc).isoformat(timespec="seconds"),
        "wall_seconds": round(finished - started, 1),
        "configs": len(configs), "runs": sum(c["n_seeds"] for c in configs), "processes": processes,
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": bool(_git("status", "--porcelain", "--untracked-files=no")),
        "machine": machine(),
        "data": {p: {"bytes": os.path.getsize(p), "sha256": _sha256(p)} for p in data_files},
    }
    path = csv_path[:-4] + ".manifest.json"
    records = []
    if os.path.exists(path):
        with open(path) as f:
            records = json.load(f)
    records.append(record)
    with open(path, "w") as f:
        json.dump(records, f, indent=2)
        f.write("\n")
    return record
