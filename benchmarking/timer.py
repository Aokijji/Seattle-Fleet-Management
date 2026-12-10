"""Measure named stages and preserve JSON benchmark history."""

import json
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter


@contextmanager
def timer(name, measurements):
    """Accumulate elapsed seconds for a section, including failed work."""
    started = perf_counter()
    try:
        yield
    finally:
        measurements[name] = measurements.get(name, 0.0) + (
            perf_counter() - started
        )


def load_runs(path):
    """Read a JSON list, accepting a missing or cleared history file."""
    path = Path(path)
    contents = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    if not contents.strip():
        return []
    history = json.loads(contents)
    if not isinstance(history, list):
        raise ValueError("Benchmark history must be a JSON list.")
    return history


def save_run(path, result):
    """Append one run and replace the history after writing it completely."""
    path = Path(path)
    history = load_runs(path)
    history.append(result)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(history, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(path)
