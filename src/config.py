"""PipelineConfig: reads file paths and database settings from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class PipelineConfig:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    sales_csv: Path
    customers_json: Path
    products_json: Path
    rejected_dir: Path
    dry_run: bool

    @classmethod
    def from_env(cls) -> "PipelineConfig":
        return cls(
            db_host=os.environ.get("DB_HOST", "localhost"),
            db_port=int(os.environ.get("DB_PORT", "5432")),
            db_name=os.environ.get("DB_NAME", "sales_db"),
            db_user=os.environ.get("DB_USER", "postgres"),
            db_password=os.environ.get("DB_PASSWORD", "postgres"),
            sales_csv=PROJECT_ROOT / os.environ.get("RAW_SALES_CSV", "data/raw/sales_2026_01.csv"),
            customers_json=PROJECT_ROOT
            / os.environ.get("RAW_CUSTOMERS_JSON", "data/raw/customers.json"),
            products_json=PROJECT_ROOT
            / os.environ.get("RAW_PRODUCTS_JSON", "data/raw/products.json"),
            rejected_dir=PROJECT_ROOT / os.environ.get("REJECTED_DIR", "data/rejected"),
            dry_run=os.environ.get("DRY_RUN", "false").strip().lower() == "true",
        )
