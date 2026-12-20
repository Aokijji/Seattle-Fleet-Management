"""Offline release and portfolio checks. Run python -m unittest discover -s tests."""
import json
import os
import sqlite3
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError

from ingestion import ingest
from planning.extract import validate

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(ingest, "__file__", f"{folder}/ingestion/ingest.py"))
        self.enterContext(patch.dict(os.environ, DATABASE_PASSWORD="test", DATABASE_PORT="5432"))
        self.enterContext(patch.object(ingest, "load_dotenv"))
        self.enterContext(patch.dict(sqlite3.adapters))
        sqlite3.register_adapter(datetime, datetime.isoformat)
        sqlite3.register_adapter(date, date.isoformat)
        sqlite3.register_adapter(Decimal, str)
        self.db = create_engine("sqlite://")
        self.addCleanup(self.db.dispose)
        schema = (ROOT / "database/schema.sql").read_text()
        with self.db.begin() as conn:
            conn.exec_driver_sql(schema.replace("GENERATED ALWAYS AS IDENTITY", ""))
        self.enterContext(patch.object(ingest, "create_engine", return_value=self.db))
        self.metadata = self.enterContext(patch.object(ingest, "get_metadata"))
        self.fetch = self.enterContext(patch.object(ingest, "get_fleet_information"))
        self.stamp = datetime(2026, 10, 20, tzinfo=timezone.utc)
        self.metadata.return_value = (self.stamp, self.stamp.date())
        self.fetch.return_value = [{"equipid": "A", "dept": "SCL", "year": " "}]

    def records(self):
        with self.db.connect() as conn:
            return conn.exec_driver_sql("SELECT equip_id, department, year FROM active_fleet").all()

    def test_blank_recovery_and_repeat_release(self):
        self.assertEqual(ingest.ingestion({}), [])
        self.assertIsNone(ingest.ingestion({}))
        self.fetch.assert_called_once()
        self.assertEqual(self.records(), [("A", "SCL", None)])

    def test_same_asset_in_later_release(self):
        ingest.ingestion({})
        self.metadata.return_value = (self.stamp.replace(hour=1), self.stamp.date())
        ingest.ingestion({})
        self.assertEqual(len(self.records()), 2)

    def test_only_cost_summary_is_skipped(self):
        self.fetch.return_value = [{"equipid": "A", "inservicecost": "100.50"},
                                   {"inservicecost": "100.50"}]
        ingest.ingestion({})
        with self.db.connect() as conn:
            total = conn.exec_driver_sql("SELECT SUM(in_service_cost) FROM active_fleet").scalar()
        self.assertEqual(total, 100.5)

    def test_changed_source(self):
        self.metadata.side_effect = [self.metadata.return_value,
                                     (self.stamp.replace(hour=1), self.stamp.date())]
        with self.assertRaisesRegex(ValueError, "Source changed"):
            ingest.ingestion({})
        self.assertEqual(self.records(), [])

    def test_invalid_asset_rolls_back_release(self):
        self.fetch.return_value = [{"equipid": "A"}, {"equipid": " "}]
        with self.assertRaisesRegex(ValueError, "rolled back"):
            ingest.ingestion({})
        self.assertEqual(self.records(), [])

    def test_duplicate_rolls_back_release(self):
        self.fetch.return_value = [{"equipid": "A"}] * 2
        with self.assertRaises(IntegrityError):
            ingest.ingestion({})
        self.assertEqual(self.records(), [])


class PortfolioTests(unittest.TestCase):
    def test_extract_contract(self):
        asset = ("2026-10-20", "release1", "A")
        validate([asset])
        for rows in ([], [asset, asset], [asset, ("2026-10-20", "release2", "B")],
                     [("2026-10-20", "release1", " ")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                validate(rows)

    def test_workbook_and_report(self):
        book = ROOT / "outputs/fleet-planning/Seattle Fleet Replacement Planning.xlsx"
        with ZipFile(book) as archive:
            self.assertIsNone(archive.testzip())
            tables = {ElementTree.fromstring(archive.read(name)).get("name")
                      for name in archive.namelist() if name.startswith("xl/tables/")}
            for name in archive.namelist():
                if name.startswith("xl/worksheets/sheet") and name.endswith(".xml"):
                    self.assertNotIn(b't="e"', archive.read(name), name)
        project = ROOT / "PowerBI-Fleet"
        for table in ("FundingResults", "AnnualDemand", "PriceSensitivity", "StrategyChoice"):
            query = project / f"Seattle Fleet.SemanticModel/definition/tables/{table}.tmdl"
            source = query.read_text(encoding="utf-8-sig")
            self.assertIn("File.Contents(PlanningWorkbook)", source)
            target = "FundingResults" if table == "StrategyChoice" else table
            self.assertIn(target, tables)
            self.assertIn(f'"{target}"', source)
        pages = project / "Seattle Fleet.Report/definition/pages"
        names = {json.loads(p.read_bytes())["displayName"] for p in pages.glob("*/page.json")}
        self.assertEqual(names, {"Fleet Overview", "Planning Priorities", "Decision Support"})
