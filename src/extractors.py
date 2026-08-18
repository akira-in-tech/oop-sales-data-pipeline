"""Extractors: read raw files and hand back plain data. No validation happens here."""

import csv
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from src.models import RawSalesRecord


class Extractor(ABC):
    """Common contract for anything that reads an input file into memory."""

    def __init__(self, file_path: str) -> None:
        self.file_path = Path(file_path)

    @abstractmethod
    def extract(self) -> list[Any]:
        """Return the records found in file_path."""

    def _require_file(self) -> None:
        if not self.file_path.is_file():
            raise FileNotFoundError(f"Input file not found: {self.file_path}")


class CSVExtractor(Extractor):
    """Reads the sales CSV, one RawSalesRecord per row."""

    EXPECTED_COLUMNS = (
        "order_id",
        "order_date",
        "customer_id",
        "product_id",
        "quantity",
        "unit_price",
        "discount_rate",
    )

    def extract(self) -> list[RawSalesRecord]:
        self._require_file()

        with self.file_path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            missing = set(self.EXPECTED_COLUMNS) - set(reader.fieldnames or [])
            if missing:
                raise ValueError(
                    f"{self.file_path} is missing expected columns: {sorted(missing)}"
                )

            return [
                RawSalesRecord(
                    order_id=row["order_id"],
                    order_date=row["order_date"],
                    customer_id=row["customer_id"],
                    product_id=row["product_id"],
                    quantity=row["quantity"],
                    unit_price=row["unit_price"],
                    discount_rate=row["discount_rate"],
                )
                for row in reader
            ]


class JSONExtractor(Extractor):
    """Reads a JSON array file (customers.json or products.json) into plain dicts.

    Returns raw dicts rather than Customer/Product objects: turning reference data
    into domain models is the transformer's job, not the extractor's.
    """

    def extract(self) -> list[dict]:
        self._require_file()

        with self.file_path.open(encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{self.file_path} is not valid JSON: {exc}") from exc

        if not isinstance(data, list):
            raise ValueError(f"{self.file_path} must contain a JSON array of records")

        return data
