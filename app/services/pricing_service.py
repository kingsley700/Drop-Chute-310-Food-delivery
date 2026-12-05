from decimal import Decimal, ROUND_HALF_UP

TAX_RATE = Decimal("0.12")
CENT = Decimal("0.01")


def _to_money(value) -> Decimal:
    """Rounds a number to two decimals, with halves rounded up (2.675 -> 2.68)."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_totals(items):
    """Returns (subtotal, tax, total) for a list of items with a price and a quantity.
    Used by both the cart and checkout so they always agree on the amounts."""
    subtotal = _to_money(sum(Decimal(str(item.price)) * item.quantity for item in items))
    tax = _to_money(subtotal * TAX_RATE)
    total = _to_money(subtotal + tax)

    return float(subtotal), float(tax), float(total)


def apply_totals(cart):
    """Sets the cart's subtotal, tax and total from its items."""
    cart.subtotal, cart.tax, cart.total = calculate_totals(cart.items)
    return cart


def is_valid_quantity(quantity) -> bool:
    """A quantity must be a positive whole number (bools are not accepted)."""
    return isinstance(quantity, int) and not isinstance(quantity, bool) and quantity > 0
