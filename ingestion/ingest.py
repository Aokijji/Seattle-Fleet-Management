"""Coordinate ingestion and configure the SQLAlchemy engine for PostgreSQL."""
import os
import json
from pathlib import Path
from dotenv import load_dotenv

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from ingestion.api_client import get_fleet_information, get_metadata, params
from ingestion.pydantic_models import Fleet
from benchmarking.timer import timer

from pydantic import ValidationError
from datetime import datetime, timezone


def apply_known_fixes(row):
    # Treat blank optional numeric and date fields as missing values.
    corrected_row = row.copy()
    for field in ("year", "estimated_replacement_year", "inservicedate", "inservicecost"):
        value = corrected_row.get(field)
        if isinstance(value, str) and not value.strip():
            corrected_row[field] = None
    return corrected_row


def insert_fleet_record(conn, fleet_details, source_updated_at, snapshot_date):
    """Map a validated API record to the database schema."""
    fleet_query = text("""
        INSERT INTO active_fleet (
            equip_id,
            license,
            year,
            make,
            model,
            description,
            department,
            in_service_date,
            estimated_replacement_year,
            equipment_type,
            in_service_cost,
            asset_weight_category,
            system_group,
            fuel_type,
            snapshot_date,
            source_updated_at
        )
        VALUES (
            :equipid,
            :license,
            :year,
            :make,
            :model,
            :descrip,
            :dept,
            :inservicedate,
            :estimated_replacement_year,
            :equipment_type,
            :inservicecost,
            :asset_weight_category,
            :system_group,
            :fuel_type,
            :snapshot_date,
            :source_updated_at
        )
    """)

    values = fleet_details.model_dump()
    if values["inservicedate"] is not None:
        values["inservicedate"] = values["inservicedate"].date()
    conn.execute(
        fleet_query,
        {**values, "source_updated_at": source_updated_at, "snapshot_date": snapshot_date},
    )


def ingestion(stages):
    """Load a complete release atomically. Return None when already loaded."""

    # API request to pull data from website and metadata
    with timer("time_metadata", stages):
        source_updated_at, snapshot_date = get_metadata()

    # Create SQLAlchemy engine
    with timer("create_engine", stages):
        load_dotenv()
        password = os.environ["DATABASE_PASSWORD"]
        engine = create_engine(URL.create(
            "postgresql+psycopg",
            username=os.getenv("DATABASE_USER", "postgres"),
            password=password,
            host=os.getenv("DATABASE_HOST", "localhost"),
            port=int(os.getenv("DATABASE_PORT", "5432")),
            database=os.getenv("DATABASE_NAME", "seattle_fleet"),
        ))

    # Preserve invalid records for a second validation pass.
    failed_rows = []

    # Skip a release already committed by a previous run.
    with timer("pre_ingestion_check", stages):
        pre_ingestion_check_query = text("""
            SELECT source_updated_at
            FROM active_fleet
            WHERE source_updated_at = :source_updated_at
            LIMIT 1
        """)

        with engine.begin() as conn:
            result = conn.execute(pre_ingestion_check_query, {
                "source_updated_at": source_updated_at
            })

            if result.first() is not None:
                return

    # Fetch a complete release and verify its source timestamp stayed stable.
    with timer("fetch_fleet", stages):
        rows = get_fleet_information()
        if not isinstance(rows, list) or not rows:
            raise ValueError("Expected a nonempty list of fleet records.")
        if len(rows) >= params["$limit"]:
            raise ValueError("API row limit reached; verify completeness before loading.")
        if not all(isinstance(row, dict) for row in rows):
            raise ValueError("Expected a list of fleet record objects.")
        if not any("equipid" in row for row in rows):
            raise ValueError("Release contains no equipment IDs.")
        latest_source_updated_at, _ = get_metadata()
        if latest_source_updated_at != source_updated_at:
            raise ValueError("Source changed during download; retry the release.")

    # Validate and insert the entire snapshot in one transaction.
    with timer("ingestion_loop", stages):
        with engine.begin() as conn:
            for row in rows:

                # Exclude the source summary row.
                if set(row) == {"inservicecost"}:
                    continue

                # Retry known blank fields after the first pass.
                try:
                    fleet_details = Fleet(**row)
                except ValidationError:
                    failed_rows.append(row)
                    continue

                insert_fleet_record(conn, fleet_details, source_updated_at, snapshot_date)

            # Apply known fixes and revalidate failed rows in the same transaction.
            unresolved_rows = []
            with timer("recover_failed_rows", stages):
                for failed_row in failed_rows:
                    corrected_row = apply_known_fixes(failed_row)
                    try:
                        fleet_details = Fleet(**corrected_row)
                    except ValidationError as e:
                        unresolved_rows.append({
                            "row": failed_row,
                            "corrected_row": corrected_row,
                            "errors": e.errors(),
                        })
                        continue

                    insert_fleet_record(conn, fleet_details, source_updated_at, snapshot_date)

            # Save only unresolved failures and roll back if any remain.
            if unresolved_rows:
                error_directory = Path(__file__).resolve().parents[1] / "data" / "errors"
                error_directory.mkdir(parents=True, exist_ok=True)
                run_timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                error_path = error_directory / f"fleet_validation_{run_timestamp}.json"
                error_path.write_text(
                    json.dumps({
                        "source_updated_at": source_updated_at.isoformat(),
                        "failed_rows": unresolved_rows,
                    }, indent=2, default=str),
                    encoding="utf-8",
                )
                raise ValueError(
                    f"{len(unresolved_rows)} rows failed validation; snapshot rolled back. "
                    f"Details: {error_path}"
                )

    return unresolved_rows
