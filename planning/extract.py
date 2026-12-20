"""Extract one validated release from PostgreSQL for the planning workbook."""

import argparse
import json
import os
from decimal import Decimal
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
QUERY = """
    SELECT snapshot_date, source_updated_at, equip_id, department, equipment_type,
           due_year, status, years_late, department_overdue_share, in_service_cost,
           oldest_threshold, cheapest_threshold, department_threshold
    FROM public.fleet_replacement_plan
    ORDER BY years_late DESC NULLS LAST, equip_id
"""


def validate(rows):
    if not rows:
        raise ValueError("No fleet records found. Run ingestion first.")
    ids = {row[2] for row in rows}
    if len(ids) != len(rows) or not all(key and key.strip() for key in ids):
        raise ValueError("Expected one nonblank ID per asset.")
    if len({row[:2] for row in rows}) != 1:
        raise ValueError("Multiple release timestamps or snapshot dates.")


def encode(value):
    return float(value) if isinstance(value, Decimal) else value.isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="Install or update the SQL view.")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    with psycopg.connect(
        host=os.getenv("DATABASE_HOST", "localhost"),
        port=int(os.getenv("DATABASE_PORT", "5432")),
        dbname=os.getenv("DATABASE_NAME", "seattle_fleet"),
        user=os.getenv("DATABASE_USER", "postgres"),
        password=os.environ["DATABASE_PASSWORD"],
        connect_timeout=5,
    ) as db:
        if args.install:
            db.execute((ROOT / "database/fleet_replacement_plan.sql").read_text(encoding="utf8"))
        rows = db.execute(QUERY).fetchall()
        validate(rows)

    for status in ("Past Due", "Due This Year", "Upcoming", "Unknown", "Outside Window"):
        group = [row for row in rows if row[6] == status]
        unpriced = sum((row[9] or 0) <= 0 for row in group)
        print(f"{status}: {len(group)} assets, {unpriced} without a usable price")
    print(f"Release: {rows[0][1].isoformat()}")
    output = ROOT / "planning/.build/data.json"
    output.parent.mkdir(exist_ok=True)
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(rows, default=encode), encoding="utf8")
    temporary.replace(output)


if __name__ == "__main__":
    main()
