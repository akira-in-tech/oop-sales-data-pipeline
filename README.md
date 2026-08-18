# OOP Sales Data Pipeline

A small, single-purpose ETL pipeline: raw CSV/JSON sales data → validate → transform →
load into PostgreSQL (star schema) → analytics SQL. Built with plain Python classes,
one responsibility per class. No frameworks beyond a Postgres driver.

Status: **structure only — no pipeline logic implemented yet.**

## Pipeline Flow

```
Raw sales CSV
Customer JSON        --> Extractors --> Validator --> Transformer --> PostgresLoader --> Analytics SQL
Product JSON                                              |
                                                            v
                                                   RejectedRecordWriter (CSV)
```

## Class Responsibilities

| Class | File | Responsibility |
|---|---|---|
| `PipelineConfig` | `src/config.py` | Reads file paths and DB settings from environment variables |
| `Extractor` (abstract), `CSVExtractor`, `JSONExtractor` | `src/extractors.py` | Read raw sales CSV / customer & product JSON |
| `SalesDataValidator` | `src/validators.py` | Checks required fields, dates, numbers, prices, foreign keys |
| `SalesDataTransformer` | `src/transformers.py` | Builds `Customer`/`Product`/`FactSalesRecord`, computes gross/discount/net sales |
| `RejectedRecordWriter` | `src/loaders.py` | Writes invalid records to a rejected-record CSV |
| `DatabaseConnection` | `src/loaders.py` | Open/commit/rollback/close Postgres connections |
| `PostgresLoader` | `src/loaders.py` | Creates tables, inserts transformed records |
| `SalesPipeline` | `src/pipeline.py` | Orchestrates extract → validate → transform → load, returns run summary |
| *(optional)* dataclasses `Customer`, `Product`, `RawSalesRecord`, `ValidSalesRecord`, `FactSalesRecord`, `RejectedRecord` | `src/models.py` | Data contract passed between classes |

`DatabaseConnection` and `PostgresLoader` share `loaders.py` rather than getting a separate
file — the PDF only calls out one loader-layer step, and a second file for one small
connection-lifecycle class would be over-splitting for a 10-minute demo.

## Database Design

Simple star schema:
- `dim_customers`, `dim_products` — dimension tables (business entities)
- `fact_sales` — fact table (measurable sales events)
- `stg_sales` — staging table for valid records before/instead of the fact load
- `etl_rejected_sales` — audit table mirroring the local rejected-record CSV

## Project Structure

```
.
├── data/
│   ├── raw/
│   │   ├── sales_2026_01.csv
│   │   ├── customers.json
│   │   └── products.json
│   └── rejected/
├── docs/
├── sql/
│   └── schema.sql
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py            (optional)
│   ├── extractors.py
│   ├── validators.py
│   ├── transformers.py
│   ├── loaders.py
│   └── pipeline.py
├── docker-compose.yml
├── main.py
├── requirements.txt
├── .env.example
└── README.md
```

## Requirements Called Out in Red (must show in the demo video)

The instructor highlighted these in red in the PDF — they are open-ended asks, not just
steps to follow, so the video needs to show the actual decision made, not just the code:

1. **More invalid-case edge cases beyond the five given examples** (p.3, item 21) —
   the sample CSV needs extra bad rows beyond unknown customer/product, zero quantity,
   negative price, bad date.
2. **Checkpoint: verify output before loading into Postgres** (p.3–4) — explicitly says to:
   - be able to check full **or at least partial** output before the DB load, and
   - have a **test environment before the prod environment**.
   Needs a visible dry-run / staging step, not just a straight-to-Postgres run.
3. **"How do you know your answer is correct?"** (p.4) — the video must state what
   evidence proves the loaded data is right (e.g., row counts match, rejected-count
   reconciles, spot-checked totals) — "came up with some solutions" is graded, not optional.
4. **More validation edge cases beyond the eight listed** (p.5, item 43) — same spirit as
   #1, applied to `SalesDataValidator` rules.
5. **Justify the schema design choice** (p.6, item 57) — star schema was chosen here;
   the video needs a short spoken rationale for why (vs. snowflake or fully normalized).

These five are tracked as their own checklist items below so they don't get lost during
implementation.

## Implementation Checklist

- [ ] **Step 1 — Structure** — done (this commit)
- [ ] **Step 2 — Demo data**: populate `sales_2026_01.csv`, `customers.json`, `products.json`
  with good + bad rows
  - [ ] 🔴 add extra invalid-case rows beyond the 5 examples
  - [ ] 🔴 decide + write down how output gets checked before the Postgres load (partial output / test env)
- [ ] **Step 3 (optional) — Models**: dataclasses in `models.py`
- [ ] **Step 4 — Extractors**: `Extractor` ABC, `CSVExtractor`, `JSONExtractor`
- [ ] **Step 5 — Validator**: `SalesDataValidator`
  - [ ] 🔴 add extra validation edge cases beyond the 8 listed
- [ ] **Step 6 — Transformer**: `SalesDataTransformer` (gross/discount/net sales)
- [ ] **Step 7 — Loader**: `RejectedRecordWriter`, `DatabaseConnection`, `PostgresLoader`
  - [ ] 🔴 write a short rationale for the star-schema choice
- [ ] **Step 8 — SQL schema**: `sql/schema.sql` (stg/dim/fact/rejected tables)
- [ ] **Step 9 — Docker Compose**: Postgres service in `docker-compose.yml`
- [ ] **Step 10 — Orchestrator**: `SalesPipeline` in `pipeline.py` + `main.py` entry point
  - [ ] 🔴 support dry-run mode so output can be checked before the DB load
- [ ] **Step 12 — Run end-to-end**: confirm all 5 tables appear in DBeaver
- [ ] **Step 13 — Analytics queries**: write + run SQL answering the 5 business questions,
  and confirm the results look correct (🔴 tie back to the "how do you know it's correct" answer)

## Explicitly Out of Scope (keep it simple)

- No ORM (raw SQL via a Postgres driver is enough for this scope)
- No web framework / API layer — this is a CLI-run batch pipeline
- No pandas — plain `csv`/`json` stdlib modules are enough for the data sizes involved
- No test framework required by the PDF, but a couple of quick sanity checks for the
  validator/transformer would help the "how do you know it's correct" answer
