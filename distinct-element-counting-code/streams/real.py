"""Real streams (R1, R2): read a log file line by line and take one field per line.

Example (NASA-style web access log, the client host is the first field):
    items, true_count = load_log("NASA_access_log_Jul95", field=0)
Any public log works; name its source and licence in the report.
"""
import gzip
import io


def iter_log(path: str, field: int = 0, sep=None, limit=None, encoding="latin-1"):
    """Yield the chosen field of each line, at most `limit` items (lines that are too short,
    such as blank lines, are skipped and do not count towards the limit)."""
    if limit is not None and limit <= 0:
        return
    opener = gzip.open if path.endswith(".gz") else open
    n = 0
    with opener(path, "rb") as raw:
        for line in io.TextIOWrapper(raw, encoding=encoding, errors="replace"):
            parts = line.split(sep)
            if len(parts) > field:
                yield parts[field]
                n += 1
                if limit is not None and n >= limit:
                    break


def load_log(path: str, field: int = 0, sep=None, limit=None):
    items = list(iter_log(path, field, sep, limit))
    return items, len(set(items))
