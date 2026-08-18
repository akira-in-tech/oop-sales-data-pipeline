# OOP Sales Data Pipeline

A small, single-purpose ETL pipeline for a junior-data-engineer scenario: raw daily
sales CSV + customer/product JSON → validate → transform → load into PostgreSQL (star
schema) → analytics SQL. Built with plain Python classes, one responsibility per class.
No ORM, no pandas, no web framework — just stdlib + a Postgres driver.

Status: **complete**. Extract → validate → transform → load → analytics all run
end to end against a real PostgreSQL database.

## Architecture

```
Raw sales CSV
Customer JSON        --> Extractors --> Validator --> Transformer --> PostgresLoader --> Analytics SQL
Product JSON                                              |
                                                            v
                                                   RejectedRecordWriter (CSV)
```

`SalesPipeline` (`src/pipeline.py`) orchestrates this: it calls each class in order and
contains no extraction/validation/transformation/SQL logic itself.

## Project Structure

```
.
├── data/
│   ├── raw/
│   │   ├── sales_2026_01.csv    # demo sales data: 5 valid rows + 11 intentionally bad rows
│   │   ├── customers.json
│   │   └── products.json
│   └── rejected/
│       └── rejected_sales.csv   # written on every run (gitignored)
├── docs/
│   └── video_demo_notes.md      # timed checklist for the demo video
├── sql/
│   ├── schema.sql                # star schema DDL
│   └── analytics.sql             # the 5 business-question queries
├── src/
│   ├── config.py                 # PipelineConfig: env vars -> settings
│   ├── models.py                 # dataclasses: the data contract
│   ├── extractors.py             # Extractor (ABC), CSVExtractor, JSONExtractor
│   ├── validators.py             # SalesDataValidator
│   ├── transformers.py           # SalesDataTransformer
│   ├── loaders.py                # DatabaseConnection, RejectedRecordWriter, PostgresLoader
│   └── pipeline.py               # SalesPipeline orchestrator
├── tests/
│   ├── smoke_test_validators.py
│   ├── smoke_test_transformers.py
│   └── smoke_test_database.py
├── docker-compose.yml
├── main.py                       # entry point
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

```bash
# 1. Virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Dependencies (psycopg2-binary, python-dotenv — nothing else)
pip install -r requirements.txt

# 3. Environment config
cp .env.example .env
# If port 5432 is already used by another local Postgres, change DB_PORT in .env
# (e.g. 5433) — docker-compose.yml reads it, so no other file needs to change.

# 4. Start PostgreSQL
docker compose up -d
```

## Running

```bash
# Dry run: extract -> validate -> transform -> rejected CSV. No database touched at all.
DRY_RUN=true python3 main.py

# Normal run: the above, plus initialize schema and load all 5 tables.
python3 main.py
```

Every run prints the **pre-load verification summary** (total / valid / rejected, with
an assertion that valid + rejected == total) before it writes anything to Postgres —
that's the checkpoint the instructor's red-highlighted notes call for. Dry-run proves it
further: it completes successfully even with the Postgres container stopped.

`tests/` holds standalone smoke tests if you want to check one stage in isolation
(`python3 tests/smoke_test_validators.py`, etc.) without running the whole pipeline.

### Analytics

```bash
docker compose exec -T postgres psql -U postgres -d sales_db < sql/analytics.sql
```

Or open `sql/analytics.sql` in DBeaver and run each labeled query individually.

### Stopping / resetting

```bash
docker compose down       # stop, keep data
docker compose down -v    # stop and delete the volume (full reset)
```

## Class Responsibilities

| Class | File | Responsibility |
|---|---|---|
| `PipelineConfig` | `src/config.py` | Reads file paths and DB settings from environment variables |
| `Extractor` (abstract), `CSVExtractor`, `JSONExtractor` | `src/extractors.py` | Read raw sales CSV / customer & product JSON |
| `SalesDataValidator` | `src/validators.py` | Checks required fields, types, formats, ranges, and foreign keys |
| `SalesDataTransformer` | `src/transformers.py` | Builds `Customer`/`Product`/`FactSalesRecord`, computes gross/discount/net sales |
| `RejectedRecordWriter` | `src/loaders.py` | Writes invalid records to a rejected-record CSV |
| `DatabaseConnection` | `src/loaders.py` | Open/commit/rollback/close Postgres connections (also a context manager) |
| `PostgresLoader` | `src/loaders.py` | Creates tables, upserts transformed records |
| `SalesPipeline` | `src/pipeline.py` | Orchestrates extract → validate → transform → load, returns a run summary |
| dataclasses `Customer`, `Product`, `RawSalesRecord`, `ValidSalesRecord`, `FactSalesRecord`, `RejectedRecord` | `src/models.py` | Data contract passed between classes |

`DatabaseConnection` and `PostgresLoader` share `loaders.py` rather than getting a
separate file — the instructor's table only calls out one loader-layer step, and
splitting one small connection-lifecycle class into its own file would be
over-engineering for a 10-minute demo.

## Database Design

A simple star schema — five tables, no snowflaking, no invented surrogate keys except
where one is unavoidable:

| Table | Kind | Key | Purpose |
|---|---|---|---|
| `dim_customers` | Dimension | `customer_id` (natural) | Who bought — name, email, region |
| `dim_products` | Dimension | `product_id` (natural) | What was sold — name, category |
| `stg_sales` | Staging | `order_id` (natural) | Validated rows, still shaped like the input — proof validation ran, independent of whether the fact load succeeds |
| `fact_sales` | Fact | `order_id` (natural) | One row per sale: quantities, prices, and the three computed money fields, with real FKs into both dimensions |
| `etl_rejected_sales` | Audit | `id` (surrogate) | Raw rows that failed validation, with the reason. Surrogate key because a rejected row's `order_id` may itself be missing, non-numeric, or duplicated — there's no reliable natural key left |

**Why star schema, not snowflake or fully normalized:** the project only needs to answer
5 fixed business questions (daily revenue, top products, top regions, top customer LTV,
rejected records), each of which is a single join from `fact_sales` to one dimension.
Snowflaking the dimensions further (e.g. splitting region into its own table) would add
joins with no query needing them. Business rules like `quantity > 0` are enforced once,
in `SalesDataValidator` — the schema has no `CHECK` constraints, to avoid the same rule
living in two places.

**Idempotent reruns:** `dim_customers`, `dim_products`, `stg_sales`, and `fact_sales` all
insert with `ON CONFLICT ... DO UPDATE` (upsert) on their natural key, so re-running the
pipeline against the same demo data updates rows in place instead of erroring or
duplicating. `etl_rejected_sales` has no natural key to upsert on, so it's truncated and
reloaded fresh each run — it represents "what the most recent run rejected."

## Requirements Called Out in Red (addressed)

The instructor highlighted these in red in the PDF — open-ended asks, not just steps to
follow:

1. **More invalid-case edge cases beyond the five given examples** (p.3, item 21) —
   `sales_2026_01.csv` has 11 bad rows total: the 5 instructor examples (unknown
   customer, unknown product, zero quantity, negative price, bad date) plus 6 more
   (discount rate > 1, discount rate < 0, non-integer quantity, missing required field,
   non-numeric price, duplicate `order_id`).
2. **Checkpoint: verify output before loading into Postgres** (p.3–4) — `DRY_RUN=true`
   runs extract/validate/transform and prints the pre-load summary without ever
   constructing a database connection; verified by running it with the Postgres
   container stopped and confirming it still succeeds.
3. **"How do you know your answer is correct?"** (p.4) — every run asserts
   `valid + rejected == total`; after loading, `fact_sales` and `etl_rejected_sales` row
   counts are checked against the validator's own counts; analytics results were
   manually cross-checked against the raw demo data (e.g. product `P200`'s $645.65 =
   order 1002's $349.00 + order 1005's $296.65, by hand).
4. **More validation edge cases beyond the eight listed** (p.5, item 43) — same 6 extra
   rules as #1, implemented as the first 6 checks in `SalesDataValidator`.
5. **Justify the schema design choice** (p.6, item 57) — see "Why star schema" above.

## Out of Scope (kept simple on purpose)

- No ORM — raw parameterized SQL via `psycopg2` is enough for 5 tables
- No web framework / API layer — this is a CLI-run batch pipeline
- No pandas — stdlib `csv`/`json` handle these data sizes fine
- No `CHECK` constraints in the schema — validation rules live in one place
  (`SalesDataValidator`), not duplicated in SQL

## Implementation Checklist

- [x] Step 1 — Structure
- [x] Step 2 — Demo data (16 rows: 5 valid, 11 intentionally bad — 🔴 6 beyond the 5 examples)
- [x] Step 3 (optional) — Models (`models.py`)
- [x] Step 4 — Extractors
- [x] Step 5 — Validator (🔴 6 edge cases beyond the 8 listed)
- [x] Step 6 — Transformer
- [x] Step 7 — Loader (🔴 star-schema rationale documented above)
- [x] Step 8 — SQL schema
- [x] Step 9 — Docker Compose
- [x] Step 10 — Orchestrator + `main.py` (🔴 dry-run mode)
- [x] Step 12 — Ran end-to-end; all 5 tables confirmed in DBeaver / `psql`
- [x] Step 13 — Analytics queries (`sql/analytics.sql`), results manually spot-checked
  against the raw demo data (🔴 "how do you know it's correct")

See `docs/video_demo_notes.md` for the timed demo checklist.
