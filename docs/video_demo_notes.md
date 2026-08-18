# Video Demo Checklist (target: 7–9 minutes)

Not a script — a checklist of what to show and say, with rough timing so the whole demo
fits. 🔴 marks an instructor red-highlighted requirement — these are not optional.

## 0. Before recording

- [ ] `docker compose up -d`, confirm `docker compose ps` shows the container running
- [ ] Terminal font large enough to read on screen
- [ ] DBeaver connected to `sales_db` (right port — check your `.env`) and ready in a tab

## 1. Project overview (0:00–1:00)

- [ ] One sentence: junior-data-engineer scenario, raw sales files → validated,
  transformed, loaded into Postgres, queried for 5 business answers
- [ ] Show the pipeline flow diagram in the README (Extractors → Validator →
  Transformer → PostgresLoader → Analytics, with RejectedRecordWriter branching off)

## 2. File / class responsibilities (1:00–2:00)

- [ ] Open the Class Responsibilities table in the README, walk down it once — one
  sentence per class, don't read code yet
- [ ] Name the one deliberate grouping decision: `DatabaseConnection` + `PostgresLoader`
  share `loaders.py` (not enough there to justify a second file)

## 3. OOP concepts (2:00–3:00)

- [ ] **Abstraction**: `Extractor(ABC)` — one abstract method, two very different
  implementations (`CSVExtractor`, `JSONExtractor`); the pipeline calls `.extract()`
  without caring which one it has
- [ ] **Single responsibility**: validator only validates, transformer only computes,
  loader only moves data — say why (a business-rule change never has to touch SQL code)
- [ ] **Data contract**: dataclasses in `models.py` — raw (all strings) → valid (typed) →
  fact (typed + computed) as three distinct classes, not one mutable object

## 4. Raw demo data and edge cases (3:00–4:00) 🔴🔴

- [ ] Open `data/raw/sales_2026_01.csv`: point out 16 rows total
- [ ] 🔴 Name the instructor's 5 required bad cases (unknown customer, unknown product,
  zero quantity, negative price, bad date) AND the 6 you added yourself: discount rate
  > 1, discount rate < 0, non-integer quantity, missing field, non-numeric price,
  duplicate `order_id` — say *why* each is realistic, not just that it exists

## 5. Validation and rejected records (4:00–5:00)

- [ ] Open `src/validators.py`, show the fixed check order — explain the design
  decision: stop at the first failing rule, so every rejection has exactly one reason
- [ ] Run `python3 tests/smoke_test_validators.py`, point at 5 valid / 11 rejected in
  the terminal output, then open `data/rejected/rejected_sales.csv` and match a couple
  of rows to what's on screen

## 6. Pre-load verification / dry-run (5:00–6:00) 🔴🔴🔴

- [ ] 🔴 Stop Postgres: `docker compose stop`
- [ ] 🔴 Run `DRY_RUN=true python3 main.py` — it still completes, prints the pre-load
  summary (total/valid/rejected + the `valid + rejected == total` check), and explicitly
  says database loading was skipped
- [ ] Say out loud: this **is** the "verify output before loading" / "test environment
  before prod" checkpoint the instructions require — not a claim, just demonstrated live
- [ ] 🔴 State your "how do you know it's correct" answer: the arithmetic check
  (`valid + rejected == total`), and later the row-count reconciliation against the DB
- [ ] Restart Postgres: `docker compose start`, wait for it to be ready

## 7. Transformation formulas (6:00–6:45)

- [ ] Open `src/transformers.py`, show the three-line formula
  (`gross_sales = quantity * unit_price`, etc.)
- [ ] Mention `Decimal` end-to-end — no `float`, no rounding drift
- [ ] Point at one manually-verified example (order 1001: 2 × 25.99 = 51.98 → discount
  5.198 → net 46.782) — you already have this printed by
  `tests/smoke_test_transformers.py` if you want it on screen

## 8. PostgreSQL star schema (6:45–7:30)

- [ ] Open `sql/schema.sql`: dim_customers, dim_products, stg_sales, fact_sales,
  etl_rejected_sales
- [ ] 🔴 Say the schema rationale out loud: star schema, chosen because there are only 5
  fixed questions to answer, each one join away from `fact_sales` — snowflaking would
  add joins nothing needs
- [ ] Name the one surrogate key (`etl_rejected_sales.id`) and why it's necessary, not
  gratuitous — rejected rows have no reliable natural key

## 9. DBeaver tables (7:30–8:00)

- [ ] Run `python3 main.py` (normal mode) live, or use the data already loaded
- [ ] Show all 5 tables exist: `stg_sales`, `dim_customers`, `dim_products`,
  `fact_sales`, `etl_rejected_sales`
- [ ] Click a `customer_id` in `fact_sales`, show it resolves in `dim_customers` — the
  star-schema join, visually, not just described

## 10. Analytics queries (8:00–8:45)

- [ ] Open `sql/analytics.sql`, run the 5 labeled queries (or `docker compose exec -T
  postgres psql -U postgres -d sales_db -f sql/analytics.sql`)
- [ ] Read one result number and manually verify it on screen — e.g. Standing Desk
  (P200) revenue = order 1002's $349.00 + order 1005's $296.65 = $645.65

## 11. Wrap-up (8:45–9:00)

- [ ] One sentence per explicitly-out-of-scope decision if time allows: no ORM, no
  pandas, no web framework, no SQL `CHECK` constraints (rules live once, in the
  validator)
- [ ] Close by pointing at the README's "Requirements Called Out in Red" section as your
  single-page proof every 🔴 item was addressed

## Don't do this

- Don't read every line of every file — this is a walkthrough, not a code review
- Don't explain what a dataclass is from first principles — assume the viewer knows
  Python, focus on *why* this project uses three of them for one sales row
- Don't skip the dry-run-with-Postgres-stopped demo (#6) — it's the single strongest
  piece of evidence for the checkpoint requirement and takes under a minute
