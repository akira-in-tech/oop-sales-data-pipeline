"""RejectedRecordWriter (local CSV), DatabaseConnection, and PostgresLoader.

Loading is kept separate from transformation: nothing here computes gross_sales or
decides whether a row is valid, it only moves already-finished records into their
destination (a CSV file or a Postgres table).
"""

import csv
from pathlib import Path

import psycopg2

from src.config import PipelineConfig
from src.models import Customer, FactSalesRecord, Product, RejectedRecord, ValidSalesRecord

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"


class RejectedRecordWriter:
    """Writes rejected sales rows to a local CSV file for a human to review."""

    FIELDNAMES = (
        "row_number",
        "order_id",
        "order_date",
        "customer_id",
        "product_id",
        "quantity",
        "unit_price",
        "discount_rate",
        "rejection_reason",
    )

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = Path(output_dir)

    def write(
        self, rejected: list[RejectedRecord], filename: str = "rejected_sales.csv"
    ) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output_path = self.output_dir / filename

        with output_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDNAMES)
            writer.writeheader()
            for record in rejected:
                writer.writerow(
                    {
                        "row_number": record.row_number,
                        "order_id": record.raw.order_id,
                        "order_date": record.raw.order_date,
                        "customer_id": record.raw.customer_id,
                        "product_id": record.raw.product_id,
                        "quantity": record.raw.quantity,
                        "unit_price": record.raw.unit_price,
                        "discount_rate": record.raw.discount_rate,
                        "rejection_reason": record.reason,
                    }
                )

        return output_path


class DatabaseConnection:
    """Owns the lifecycle of one PostgreSQL connection: open, commit, rollback, close.

    Also works as a context manager: `with DatabaseConnection(config) as conn:` commits
    on a clean exit and rolls back if an exception happened, so callers can't forget to
    close a connection they opened.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self._config = config
        self._conn = None

    def open(self):
        self._conn = psycopg2.connect(
            host=self._config.db_host,
            port=self._config.db_port,
            dbname=self._config.db_name,
            user=self._config.db_user,
            password=self._config.db_password,
        )
        return self._conn

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self):
        return self.open()

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        self.close()


class PostgresLoader:
    """Creates tables (from sql/schema.sql) and inserts already-transformed records.

    Every insert uses ON CONFLICT (upsert) on the table's natural key, so re-running
    the pipeline against the same demo data during development updates rows in place
    instead of erroring on a duplicate key or piling up duplicate data. The one
    exception is etl_rejected_sales: rejected rows have no reliable natural key (their
    order_id may itself be missing, non-numeric, or duplicated), so that table is
    cleared and reloaded fresh each run, representing "what the most recent run
    rejected" rather than an ever-growing log.
    """

    def __init__(self, connection) -> None:
        self._conn = connection

    def initialize_schema(self) -> None:
        sql = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._conn.cursor() as cur:
            cur.execute(sql)

    def load_customers(self, customers: list[Customer]) -> None:
        sql = """
            INSERT INTO dim_customers (customer_id, name, email, region)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (customer_id) DO UPDATE SET
                name = EXCLUDED.name,
                email = EXCLUDED.email,
                region = EXCLUDED.region
        """
        with self._conn.cursor() as cur:
            cur.executemany(
                sql, [(c.customer_id, c.name, c.email, c.region) for c in customers]
            )

    def load_products(self, products: list[Product]) -> None:
        sql = """
            INSERT INTO dim_products (product_id, name, category)
            VALUES (%s, %s, %s)
            ON CONFLICT (product_id) DO UPDATE SET
                name = EXCLUDED.name,
                category = EXCLUDED.category
        """
        with self._conn.cursor() as cur:
            cur.executemany(sql, [(p.product_id, p.name, p.category) for p in products])

    def load_staging(self, records: list[ValidSalesRecord]) -> None:
        sql = """
            INSERT INTO stg_sales (
                order_id, order_date, customer_id, product_id,
                quantity, unit_price, discount_rate
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (order_id) DO UPDATE SET
                order_date = EXCLUDED.order_date,
                customer_id = EXCLUDED.customer_id,
                product_id = EXCLUDED.product_id,
                quantity = EXCLUDED.quantity,
                unit_price = EXCLUDED.unit_price,
                discount_rate = EXCLUDED.discount_rate
        """
        with self._conn.cursor() as cur:
            cur.executemany(
                sql,
                [
                    (
                        r.order_id,
                        r.order_date,
                        r.customer_id,
                        r.product_id,
                        r.quantity,
                        r.unit_price,
                        r.discount_rate,
                    )
                    for r in records
                ],
            )

    def load_fact_sales(self, facts: list[FactSalesRecord]) -> None:
        sql = """
            INSERT INTO fact_sales (
                order_id, order_date, customer_id, product_id, quantity,
                unit_price, discount_rate, gross_sales, discount_amount, net_sales
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (order_id) DO UPDATE SET
                order_date = EXCLUDED.order_date,
                customer_id = EXCLUDED.customer_id,
                product_id = EXCLUDED.product_id,
                quantity = EXCLUDED.quantity,
                unit_price = EXCLUDED.unit_price,
                discount_rate = EXCLUDED.discount_rate,
                gross_sales = EXCLUDED.gross_sales,
                discount_amount = EXCLUDED.discount_amount,
                net_sales = EXCLUDED.net_sales
        """
        with self._conn.cursor() as cur:
            cur.executemany(
                sql,
                [
                    (
                        f.order_id,
                        f.order_date,
                        f.customer_id,
                        f.product_id,
                        f.quantity,
                        f.unit_price,
                        f.discount_rate,
                        f.gross_sales,
                        f.discount_amount,
                        f.net_sales,
                    )
                    for f in facts
                ],
            )

    def load_rejected(self, rejected: list[RejectedRecord]) -> None:
        insert_sql = """
            INSERT INTO etl_rejected_sales (
                row_number, order_id, order_date, customer_id, product_id,
                quantity, unit_price, discount_rate, rejection_reason
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        with self._conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE etl_rejected_sales")
            cur.executemany(
                insert_sql,
                [
                    (
                        r.row_number,
                        r.raw.order_id,
                        r.raw.order_date,
                        r.raw.customer_id,
                        r.raw.product_id,
                        r.raw.quantity,
                        r.raw.unit_price,
                        r.raw.discount_rate,
                        r.reason,
                    )
                    for r in rejected
                ],
            )
