"""SalesPipeline: orchestrates extract -> validate -> transform -> load.

It coordinates the existing classes and contains no extraction, validation,
transformation, or SQL logic of its own -- that all stays in the classes that
already own it.
"""

from dataclasses import dataclass
from pathlib import Path

from src.config import PipelineConfig
from src.extractors import CSVExtractor, JSONExtractor
from src.loaders import DatabaseConnection, PostgresLoader, RejectedRecordWriter
from src.transformers import SalesDataTransformer
from src.validators import SalesDataValidator


@dataclass
class PipelineRunSummary:
    total_records: int
    valid_records: int
    rejected_records: int
    fact_records: int
    rejected_csv_path: Path
    dry_run: bool
    database_loaded: bool


class SalesPipeline:
    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(self) -> PipelineRunSummary:
        # --- Extract ---
        sales = CSVExtractor(self.config.sales_csv).extract()
        customers_raw = JSONExtractor(self.config.customers_json).extract()
        products_raw = JSONExtractor(self.config.products_json).extract()

        # --- Transform reference data ---
        transformer = SalesDataTransformer()
        customers = transformer.transform_customers(customers_raw)
        products = transformer.transform_products(products_raw)

        # --- Validate ---
        validator = SalesDataValidator(customers=customers_raw, products=products_raw)
        valid, rejected = validator.validate(sales)

        # --- Transform valid sales ---
        facts = transformer.transform_sales(valid)

        # --- Pre-load verification (must happen before any DB write) ---
        total = len(sales)
        print("=== Pre-load verification summary ===")
        print(f"total input records: {total}")
        print(f"valid records:       {len(valid)}")
        print(f"rejected records:    {len(rejected)}")
        assert len(valid) + len(rejected) == total, "valid + rejected must equal total"
        print("valid + rejected == total input: OK")

        # --- Rejected output ---
        rejected_csv_path = RejectedRecordWriter(self.config.rejected_dir).write(rejected)
        print(f"rejected CSV written to: {rejected_csv_path}")

        # --- Database load (skipped entirely in dry-run mode) ---
        database_loaded = False
        if self.config.dry_run:
            print("DRY_RUN is true: skipping PostgreSQL connection and table loads.")
        else:
            with DatabaseConnection(self.config) as conn:
                loader = PostgresLoader(conn)
                loader.initialize_schema()
                loader.load_customers(customers)
                loader.load_products(products)
                loader.load_staging(valid)
                loader.load_fact_sales(facts)
                loader.load_rejected(rejected)
            database_loaded = True
            print("Database load complete.")

        return PipelineRunSummary(
            total_records=total,
            valid_records=len(valid),
            rejected_records=len(rejected),
            fact_records=len(facts),
            rejected_csv_path=rejected_csv_path,
            dry_run=self.config.dry_run,
            database_loaded=database_loaded,
        )
