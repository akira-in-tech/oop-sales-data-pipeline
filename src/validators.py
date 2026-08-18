"""SalesDataValidator: turns raw sales rows into ValidSalesRecord or RejectedRecord."""

from datetime import datetime
from decimal import Decimal, InvalidOperation

from src.models import RawSalesRecord, RejectedRecord, ValidSalesRecord

DATE_FORMAT = "%Y-%m-%d"
DATE_FORMAT_LABEL = "YYYY-MM-DD"


class SalesDataValidator:
    """Checks each raw sales row and sorts it into a valid or rejected record.

    Checks run in a fixed order and stop at the first failure, so every rejected
    record has exactly one reason. A row could technically break more than one rule
    at once, but reporting only the first keeps the rejected-record output simple to
    read and explain, instead of a noisy list of every problem found.
    """

    def __init__(self, customers: list[dict], products: list[dict]) -> None:
        self._known_customer_ids = {c["customer_id"] for c in customers}
        self._known_product_ids = {p["product_id"] for p in products}
        self._seen_order_ids: set[int] = set()

    def validate(
        self, raw_records: list[RawSalesRecord]
    ) -> tuple[list[ValidSalesRecord], list[RejectedRecord]]:
        self._seen_order_ids = set()
        valid: list[ValidSalesRecord] = []
        rejected: list[RejectedRecord] = []

        for row_number, raw in enumerate(raw_records, start=1):
            reason = self._find_rejection_reason(raw)
            if reason is None:
                valid.append(self._to_valid_record(raw))
            else:
                rejected.append(RejectedRecord(raw=raw, reason=reason, row_number=row_number))

        return valid, rejected

    def _find_rejection_reason(self, raw: RawSalesRecord) -> str | None:
        required = {
            "order_id": raw.order_id,
            "order_date": raw.order_date,
            "customer_id": raw.customer_id,
            "product_id": raw.product_id,
            "quantity": raw.quantity,
            "unit_price": raw.unit_price,
            "discount_rate": raw.discount_rate,
        }
        missing = [name for name, value in required.items() if not value or not value.strip()]
        if missing:
            return f"missing required field(s): {', '.join(missing)}"

        try:
            order_id = int(raw.order_id)
        except ValueError:
            return f"order_id '{raw.order_id}' is not an integer"

        if order_id in self._seen_order_ids:
            return f"duplicate order_id {order_id}"
        self._seen_order_ids.add(order_id)

        try:
            datetime.strptime(raw.order_date, DATE_FORMAT)
        except ValueError:
            return f"order_date '{raw.order_date}' is not a valid {DATE_FORMAT_LABEL} date"

        try:
            quantity = int(raw.quantity)
        except ValueError:
            return f"quantity '{raw.quantity}' is not an integer"
        if quantity <= 0:
            return f"quantity {quantity} must be greater than zero"

        try:
            unit_price = Decimal(raw.unit_price)
        except InvalidOperation:
            return f"unit_price '{raw.unit_price}' is not a valid number"
        if unit_price <= 0:
            return f"unit_price {unit_price} must be greater than zero"

        try:
            discount_rate = Decimal(raw.discount_rate)
        except InvalidOperation:
            return f"discount_rate '{raw.discount_rate}' is not a valid number"
        if not (Decimal("0") <= discount_rate <= Decimal("1")):
            return f"discount_rate {discount_rate} must be between 0 and 1"

        if raw.customer_id not in self._known_customer_ids:
            return f"unknown customer_id '{raw.customer_id}'"

        if raw.product_id not in self._known_product_ids:
            return f"unknown product_id '{raw.product_id}'"

        return None

    def _to_valid_record(self, raw: RawSalesRecord) -> ValidSalesRecord:
        return ValidSalesRecord(
            order_id=int(raw.order_id),
            order_date=datetime.strptime(raw.order_date, DATE_FORMAT).date(),
            customer_id=raw.customer_id,
            product_id=raw.product_id,
            quantity=int(raw.quantity),
            unit_price=Decimal(raw.unit_price),
            discount_rate=Decimal(raw.discount_rate),
        )
