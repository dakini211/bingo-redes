"""Keep the existing dollar-based UI and SQLite format, but calculate in cents."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def cents(value, *, stored=False) -> int:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Invalid amount") from exc
    # Leave enough precision for a cent to survive a SQLite REAL round trip.
    if not amount.is_finite() or amount.copy_abs() >= 10**13:
        raise ValueError("Amount outside supported range")
    rounded = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if not stored and amount != rounded:
        raise ValueError("Use at most two decimal places")
    return int(rounded * 100)
