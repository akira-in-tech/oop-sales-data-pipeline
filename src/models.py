"""Data contract for the pipeline: the shape of data at each stage.

raw (str fields, unvalidated) -> valid (typed, checked) -> fact (with computed sales figures)
Customer/Product are reference data, loaded straight from JSON via the transformer.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class Customer:
    customer_id: str
    name: str
    email: str
    region: str


@dataclass
class Product:
    product_id: str
    name: str
    category: str


@dataclass
class RawSalesRecord:
    """One CSV row, exactly as read. All fields are strings until validated."""

    order_id: str
    order_date: str
    customer_id: str
    product_id: str
    quantity: str
    unit_price: str
    discount_rate: str


@dataclass
class ValidSalesRecord:
    """A RawSalesRecord that passed validation, with fields converted to real types."""

    order_id: int
    order_date: date
    customer_id: str
    product_id: str
    quantity: int
    unit_price: Decimal
    discount_rate: Decimal


@dataclass
class FactSalesRecord:
    """A ValidSalesRecord plus the computed sales figures, ready to load."""

    order_id: int
    order_date: date
    customer_id: str
    product_id: str
    quantity: int
    unit_price: Decimal
    discount_rate: Decimal
    gross_sales: Decimal
    discount_amount: Decimal
    net_sales: Decimal


@dataclass
class RejectedRecord:
    """A raw record that failed validation, kept with the reason it was rejected."""

    raw: RawSalesRecord
    reason: str
    row_number: int | None = None
