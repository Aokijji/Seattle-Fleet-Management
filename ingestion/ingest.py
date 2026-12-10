"""Coordinate ingestion and configure the SQLAlchemy engine for PostgreSQL."""
import os
import json
from pathlib import Path
from dotenv import load_dotenv

from sqlalchemy import create_engine, text

from ingestion.api_client import get_fleet_information
from ingestion.api_client import get_metadata
from ingestion.pydantic_models import Fleet
from benchmarking.timer import timer

from pydantic import ValidationError
from datetime import datetime, timezone


def apply_known_fixes(row):
    # 1. Treat blank optional numeric and date fields as missing values.
    corrected_row = row.copy()
    for field in ("year", "estimated_replacement_year", "inservicedate", "inservicecost"):
        value = corrected_row.get(field)
        if isinstance(value, str) and not value.strip():
            corrected_row[field] = None
    return corrected_row


def insert_fleet_record(conn, fleet_details, source_updated_at, snapshot_date):
    # 6.3 Store each dictionary variable(not necessary for visual purposes)
    equipid = fleet_details.equipid
    licence = fleet_details.license
    year = fleet_details.year 
    make = fleet_details.make
    model = fleet_details.model 
    descrip = fleet_details.descrip
    dept = fleet_details.dept
    inservicedate = fleet_details.inservicedate
    estimated_replacement_year = fleet_details.estimated_replacement_year
    equipment_type = fleet_details.equipment_type
    inservicecost = fleet_details.inservicecost
    asset_weight_category = fleet_details.asset_weight_category
    system_group = fleet_details.system_group
    fuel_type = fleet_details.fuel_type


    # 6.4 Query for insertion into table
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
            :equip_id,
            :license,
            :year,
            :make,
            :model,
            :description,
            :department,
            :in_service_date,
            :estimated_replacement_year,
            :equipment_type,
            :in_service_cost,
            :asset_weight_category,
            :system_group,
            :fuel_type,
            :snapshot_date,
            :source_updated_at
        )
    """)

    # 6.5 Insert using the snapshot transaction.
    conn.execute(fleet_query, {
        "equip_id": equipid,
        "license": licence,
        "year": year,
        "make": make,
        "model": model,
        "description": descrip,
        "department": dept,
        "in_service_date": inservicedate.date() if inservicedate is not None else None,
        "estimated_replacement_year": estimated_replacement_year,
        "equipment_type": equipment_type,
        "in_service_cost": inservicecost,
        "asset_weight_category": asset_weight_category,
        "system_group": system_group,
        "fuel_type": fuel_type,
        "snapshot_date": snapshot_date,
        "source_updated_at": source_updated_at,
    })



'''
------------------------
Pull data from seattle fleet website and inport it into postgre local database
------------------------
'''
def ingestion(stages):

    # 1. API request to pull data from website and metadata
    with timer("time_metadata", stages):
        source_updated_at, snapshot_date = get_metadata()

    # 2. Create SQLAlchemy engine
    with timer("create_engine", stages):
        load_dotenv()
        password = os.environ["DATABASE_PASSWORD"]
        engine = create_engine(f"postgresql+psycopg://postgres:{password}@localhost:5432/seattle_fleet")

    # 3. List of key value failed rows with its error("row": row, "error": e.error)
    failed_rows = []

    # 4. Pre-ingestion check to see if the current fleet snapshot has already been ingested
    with timer("pre_ingestion_check", stages):
        pre_ingestion_check_query = text("""
            SELECT source_updated_at
            FROM active_fleet
            WHERE source_updated_at = :source_updated_at
            LIMIT 1
        """)

        with engine.begin() as conn:
            result = conn.execute(pre_ingestion_check_query, {
                "source_updated_at" : source_updated_at
            })

            if result.first() is not None:
                return




    # 5. Fetch a complete release and verify its source timestamp stayed stable.
    with timer("fetch_fleet", stages):
        rows = get_fleet_information()
        if not isinstance(rows, list) or not rows:
            raise ValueError("Expected a nonempty list of fleet records.")
        from ingestion.api_client import params
        if len(rows) >= params["$limit"]:
            raise ValueError("API row limit reached; verify completeness before loading.")
        latest_source_updated_at, _ = get_metadata()
        if latest_source_updated_at != source_updated_at:
            raise ValueError("Source changed during download; retry the release.")

    # 6. Validate and insert the entire snapshot in one transaction.
    with timer("ingestion_loop", stages):
        with engine.begin() as conn:
            for row in rows:
            
                # 6.1 Skip row of total inservice cost
                if "equipid" not in row:
                    continue


                # 6.2 Validate row, if it fails add to faile rows list for later handling
                try:
                    fleet_details = Fleet(**row)
                except ValidationError as e:
                    failed_rows.append({
                        "row": row,
                        "errors" : e.errors()
                    })
                    continue

                insert_fleet_record(conn, fleet_details, source_updated_at, snapshot_date)

            # 6.3 Apply known fixes and revalidate failed rows in the same transaction.
            unresolved_rows = []
            with timer("recover_failed_rows", stages):
                for failure in failed_rows:
                    corrected_row = apply_known_fixes(failure["row"])
                    try:
                        fleet_details = Fleet(**corrected_row)
                    except ValidationError as e:
                        unresolved_rows.append({
                            "row": failure["row"],
                            "corrected_row": corrected_row,
                            "errors": e.errors(),
                        })
                        continue

                    insert_fleet_record(conn, fleet_details, source_updated_at, snapshot_date)

            # 7. Save only unresolved failures and roll back if any remain.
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
