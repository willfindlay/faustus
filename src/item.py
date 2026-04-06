"""Parse item price from PoE clipboard text."""

import re
from dataclasses import dataclass

_NOTE_RE = re.compile(
    r"^Note:\s*~\s*(?:b/o|price)\s+([\d,.\s]+)\s+(\S+)",
    re.MULTILINE | re.IGNORECASE,
)


@dataclass(frozen=True)
class ItemPrice:
    """Extracted price info from a PoE item's clipboard text."""

    amount: int
    currency: str


def parse_price(clipboard_text: str) -> ItemPrice | None:
    """Parse price and currency from PoE clipboard text.

    Returns None if no valid Note line with price is found.
    """
    match = _NOTE_RE.search(clipboard_text)
    if not match:
        return None

    try:
        amount = _parse_int(match.group(1))
    except ValueError:
        return None

    if amount < 1:
        return None

    currency = match.group(2).strip().lower()
    return ItemPrice(amount=amount, currency=currency)


def _parse_int(raw: str) -> int:
    """Parse integer from string, stripping thousand separators."""
    normalized = re.sub(r"[^\d]", "", raw.strip())
    if not normalized:
        raise ValueError(f"invalid price: {raw!r}")
    return int(normalized)
