"""Run snapshot ingestion and save named timings to runs.json."""

from datetime import datetime, timezone
from pathlib import Path

from benchmarking.timer import load_runs, save_run, timer
from ingestion.api_client import params
from ingestion.ingest import ingestion


HISTORY_PATH = Path(__file__).with_name("runs.json")


def run_benchmark(history_path=HISTORY_PATH):
    # 1. Verify existing history before starting the request.
    load_runs(history_path)
    stages = {}
    total = {}
    result = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "status": "failed",
        "requested_limit": params.get("$limit"),
        "stages": stages,
    }

    try:
        # 2. Measure the complete run and each implemented section.
        with timer("total_seconds", total):
            unresolved_rows = ingestion(stages)

        result["status"] = "skipped" if unresolved_rows is None else "success"

    except Exception as error:
        # 3. Preserve the failure type and let the caller receive the error.
        result["error_type"] = type(error).__name__
        raise

    finally:
        # 4. Timers have recorded their durations before history is saved.
        result["total_seconds"] = total["total_seconds"]
        save_run(history_path, result)

    return result


def main():
    result = run_benchmark()
    print(
        f"Status: {result['status']}, "
        f"elapsed: {result['total_seconds']:.3f} seconds"
    )


if __name__ == "__main__":
    main()
