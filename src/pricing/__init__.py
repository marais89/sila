"""Pure, non-binding pilot quotes."""


class InvalidQuantity(ValueError):
    """Quantity cannot be quoted for this offer."""


def quote(
    quantity: int,
    *,
    base_millimes: int,
    floor_millimes: int,
    available: int,
    step: int,
    tiers: tuple[tuple[int, int], ...] = (),
) -> tuple[int, int]:
    """Return unit price and subtotal excluding freight, in millimes."""
    if (
        any(
            type(v) is not int for v in (base_millimes, floor_millimes, available, step)
        )
        or base_millimes <= 0
        or not 0 <= floor_millimes <= base_millimes
        or step <= 0
        or available < 0
        or not isinstance(tiers, tuple)
    ):
        raise ValueError("invalid_pricing")
    if type(quantity) is not int or not 0 < quantity <= available or quantity % step:
        raise InvalidQuantity("invalid_quantity")
    discount = last_threshold = last_rate = 0
    for pair in tiers:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("invalid_pricing")
        threshold, rate = pair
        if (
            type(threshold) is not int
            or type(rate) is not int
            or threshold <= last_threshold
            or not last_rate < rate < 10000
        ):
            raise ValueError("invalid_pricing")
        if threshold <= quantity:
            discount = rate
        last_threshold, last_rate = pair
    net = max(1, floor_millimes, (base_millimes * (10000 - discount) + 5000) // 10000)
    return net, net * quantity
