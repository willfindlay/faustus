"""Discount calculation and currency conversion for repricing."""

import math
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum


class Action(Enum):
    REPRICE = "reprice"
    MOVE_TO_INVENTORY = "move_to_inventory"


@dataclass(frozen=True)
class PriceResult:
    """Result of a repricing calculation."""

    action: Action
    new_amount: int = 0
    new_currency: str = ""


def compute_new_price(
    amount: int,
    currency: str,
    discount: float,
    chain: list[str],
    get_rate: Callable[[str, str], float],
) -> PriceResult:
    """Compute the next discounted price for an item.

    Applies the discount multiplier to the current price. If the result drops
    below 1, converts to the next currency in the chain. If already at the
    lowest currency and price cannot decrease, signals move-to-inventory.
    """
    new_amount = math.floor(amount * discount)

    # Force progress if rounding leaves price unchanged
    if new_amount == amount:
        new_amount = amount - 1

    if new_amount >= 1:
        return PriceResult(Action.REPRICE, new_amount, currency)

    # Need to convert down the chain
    if currency not in chain:
        return PriceResult(Action.MOVE_TO_INVENTORY)

    idx = chain.index(currency)
    if idx >= len(chain) - 1:
        return PriceResult(Action.MOVE_TO_INVENTORY)

    next_currency = chain[idx + 1]
    rate = get_rate(currency, next_currency)
    converted_full = math.floor(amount * rate)
    discounted = math.floor(converted_full * discount)

    if discounted == converted_full:
        discounted = converted_full - 1

    if discounted >= 1:
        return PriceResult(Action.REPRICE, discounted, next_currency)

    return PriceResult(Action.MOVE_TO_INVENTORY)
