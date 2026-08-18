"""Pre-load checkpoint: extract + validate + transform the demo files, print the results.

Run from the project root (or anywhere): python3 tests/smoke_test_transformers.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))  # so `from src...` works regardless of cwd

from src.extractors import CSVExtractor, JSONExtractor  # noqa: E402
from src.transformers import SalesDataTransformer  # noqa: E402
from src.validators import SalesDataValidator  # noqa: E402

SALES_CSV = PROJECT_ROOT / "data" / "raw" / "sales_2026_01.csv"
CUSTOMERS_JSON = PROJECT_ROOT / "data" / "raw" / "customers.json"
PRODUCTS_JSON = PROJECT_ROOT / "data" / "raw" / "products.json"


def main() -> None:
    sales = CSVExtractor(SALES_CSV).extract()
    customers_raw = JSONExtractor(CUSTOMERS_JSON).extract()
    products_raw = JSONExtractor(PRODUCTS_JSON).extract()

    validator = SalesDataValidator(customers=customers_raw, products=products_raw)
    valid, rejected = validator.validate(sales)

    transformer = SalesDataTransformer()
    customers = transformer.transform_customers(customers_raw)
    products = transformer.transform_products(products_raw)
    facts = transformer.transform_sales(valid)

    print(f"valid sales records:    {len(valid)}")
    print(f"rejected sales records: {len(rejected)}")

    print("\n--- Customer objects ---")
    for c in customers:
        print(" ", c)

    print("\n--- Product objects ---")
    for p in products:
        print(" ", p)

    print("\n--- FactSalesRecord objects ---")
    for f in facts:
        print(
            f"  order_id={f.order_id} qty={f.quantity} unit_price={f.unit_price} "
            f"discount_rate={f.discount_rate} -> gross_sales={f.gross_sales} "
            f"discount_amount={f.discount_amount} net_sales={f.net_sales}"
        )

    print("\n--- manual verification (order_id 1001) ---")
    sample = next(f for f in facts if f.order_id == 1001)
    expected_gross = sample.quantity * sample.unit_price
    expected_discount = expected_gross * sample.discount_rate
    expected_net = expected_gross - expected_discount
    print(f"  gross_sales:     {sample.quantity} * {sample.unit_price} = {expected_gross}")
    print(f"  discount_amount: {expected_gross} * {sample.discount_rate} = {expected_discount}")
    print(f"  net_sales:       {expected_gross} - {expected_discount} = {expected_net}")

    assert sample.gross_sales == expected_gross
    assert sample.discount_amount == expected_discount
    assert sample.net_sales == expected_net
    print("  matches the FactSalesRecord fields above: OK")


if __name__ == "__main__":
    main()
