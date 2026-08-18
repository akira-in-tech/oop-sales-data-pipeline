"""SalesDataTransformer: converts extracted/validated data into loadable models.

Assumes its inputs are already correct — customer/product rows come straight from
JSONExtractor, and sales records have already passed SalesDataValidator. This class
does not re-check anything; that separation keeps validation rules out of the
transformation math, and vice versa.
"""

from src.models import Customer, FactSalesRecord, Product, ValidSalesRecord


class SalesDataTransformer:
    def transform_customers(self, customers: list[dict]) -> list[Customer]:
        return [
            Customer(
                customer_id=row["customer_id"],
                name=row["name"],
                email=row["email"],
                region=row["region"],
            )
            for row in customers
        ]

    def transform_products(self, products: list[dict]) -> list[Product]:
        return [
            Product(
                product_id=row["product_id"],
                name=row["name"],
                category=row["category"],
            )
            for row in products
        ]

    def transform_sales(self, valid_records: list[ValidSalesRecord]) -> list[FactSalesRecord]:
        return [self._to_fact_record(record) for record in valid_records]

    def _to_fact_record(self, record: ValidSalesRecord) -> FactSalesRecord:
        gross_sales = record.quantity * record.unit_price
        discount_amount = gross_sales * record.discount_rate
        net_sales = gross_sales - discount_amount

        return FactSalesRecord(
            order_id=record.order_id,
            order_date=record.order_date,
            customer_id=record.customer_id,
            product_id=record.product_id,
            quantity=record.quantity,
            unit_price=record.unit_price,
            discount_rate=record.discount_rate,
            gross_sales=gross_sales,
            discount_amount=discount_amount,
            net_sales=net_sales,
        )
