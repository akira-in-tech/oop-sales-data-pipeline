"""Pre-load checkpoint: extract + validate the demo sales file, print the results.

Run from the project root (or anywhere): python3 tests/smoke_test_validators.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))  # so `from src...` works regardless of cwd

from src.extractors import CSVExtractor, JSONExtractor  # noqa: E402
from src.validators import SalesDataValidator  # noqa: E402

SALES_CSV = PROJECT_ROOT / "data" / "raw" / "sales_2026_01.csv"
CUSTOMERS_JSON = PROJECT_ROOT / "data" / "raw" / "customers.json"
PRODUCTS_JSON = PROJECT_ROOT / "data" / "raw" / "products.json"


def main() -> None:
    sales = CSVExtractor(SALES_CSV).extract()
    customers = JSONExtractor(CUSTOMERS_JSON).extract()
    products = JSONExtractor(PRODUCTS_JSON).extract()

    validator = SalesDataValidator(customers=customers, products=products)
    valid, rejected = validator.validate(sales)

    print(f"total rows read:   {len(sales)}")
    print(f"valid records:     {len(valid)}")
    print(f"rejected records:  {len(rejected)}")

    print("\n--- rejected rows ---")
    for r in rejected:
        print(f"row {r.row_number:>2} | order_id={r.raw.order_id!r:>6} | reason: {r.reason}")

    print("\n--- sample valid records (first 3) ---")
    for v in valid[:3]:
        print(" ", v)


if __name__ == "__main__":
    main()
