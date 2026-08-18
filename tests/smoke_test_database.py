"""Full pre-load-through-load checkpoint against a real PostgreSQL database.

Extract -> Validate -> Transform -> write rejected CSV -> connect -> init schema -> load.
Prints the pre-load verification summary (the instructor's red-highlighted checkpoint)
*before* touching PostgreSQL, then reports row counts and a sample of fact_sales after
loading.

Prerequisite: `docker compose up -d` (see README).
Run from the project root (or anywhere): python3 tests/smoke_test_database.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))  # so `from src...` works regardless of cwd

from src.config import PipelineConfig  # noqa: E402
from src.extractors import CSVExtractor, JSONExtractor  # noqa: E402
from src.loaders import DatabaseConnection, PostgresLoader, RejectedRecordWriter  # noqa: E402
from src.transformers import SalesDataTransformer  # noqa: E402
from src.validators import SalesDataValidator  # noqa: E402

TABLES = ("stg_sales", "dim_customers", "dim_products", "fact_sales", "etl_rejected_sales")


def main() -> None:
    config = PipelineConfig.from_env()

    # --- Extract ---
    sales = CSVExtractor(config.sales_csv).extract()
    customers_raw = JSONExtractor(config.customers_json).extract()
    products_raw = JSONExtractor(config.products_json).extract()

    # --- Validate ---
    validator = SalesDataValidator(customers=customers_raw, products=products_raw)
    valid, rejected = validator.validate(sales)

    # --- Pre-load verification checkpoint (must happen before any DB write) ---
    print("=== Pre-load verification summary ===")
    print(f"total input records: {len(sales)}")
    print(f"valid records:       {len(valid)}")
    print(f"rejected records:    {len(rejected)}")
    assert len(valid) + len(rejected) == len(sales), "valid + rejected must equal total"
    print("valid + rejected == total input: OK\n")

    # --- Transform ---
    transformer = SalesDataTransformer()
    customers = transformer.transform_customers(customers_raw)
    products = transformer.transform_products(products_raw)
    facts = transformer.transform_sales(valid)

    # --- Write rejected CSV ---
    rejected_path = RejectedRecordWriter(config.rejected_dir).write(rejected)
    print(f"rejected CSV written to: {rejected_path}")
    print(f"rejected CSV row count (excl. header): {len(rejected_path.read_text().splitlines()) - 1}\n")

    # --- Connect, init schema, load ---
    with DatabaseConnection(config) as conn:
        loader = PostgresLoader(conn)
        loader.initialize_schema()
        loader.load_customers(customers)
        loader.load_products(products)
        loader.load_staging(valid)
        loader.load_fact_sales(facts)
        loader.load_rejected(rejected)

    # --- Verify: row counts ---
    print("=== Row counts after load ===")
    with DatabaseConnection(config) as conn:
        with conn.cursor() as cur:
            for table in TABLES:
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                (count,) = cur.fetchone()
                print(f"  {table:<20} {count}")

        # --- Verify: sample fact_sales rows ---
        print("\n=== Sample fact_sales rows ===")
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT order_id, customer_id, product_id, gross_sales, discount_amount, net_sales
                FROM fact_sales
                ORDER BY order_id
                """
            )
            for row in cur.fetchall():
                order_id, customer_id, product_id, gross_sales, discount_amount, net_sales = row
                print(
                    f"  order_id={order_id} customer_id={customer_id} product_id={product_id} "
                    f"gross_sales={gross_sales} discount_amount={discount_amount} net_sales={net_sales}"
                )


if __name__ == "__main__":
    main()
