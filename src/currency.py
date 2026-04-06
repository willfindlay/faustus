"""Exchange rate fetching and caching from poe.ninja."""

import logging
import time
from dataclasses import dataclass, field

import requests

logger = logging.getLogger(__name__)

CACHE_TTL = 3600  # 1 hour

POE1_API_URL = "https://poe.ninja/poe1/api/economy/exchange/current/overview"
POE2_API_URL = "https://poe.ninja/poe2/api/economy/exchange/current/overview"

POE1_CHAIN = ["mirror", "divine", "chaos"]
POE2_CHAIN = ["mirror", "divine", "chaos", "exalted"]

_USER_AGENT = "faustus/0.1.0"


@dataclass
class CurrencyData:
    """Cached poe.ninja exchange rates."""

    # Maps currency trade ID -> primaryValue (chaos-equivalent for PoE1)
    primary_values: dict[str, float] = field(default_factory=dict)
    fetched_at: float = 0.0

    @property
    def is_stale(self) -> bool:
        return time.time() - self.fetched_at > CACHE_TTL


# Module-level cache keyed by (game, league)
_cache: dict[tuple[str, str], CurrencyData] = {}


def get_exchange_rate(
    game: str, league: str, from_currency: str, to_currency: str
) -> float:
    """Return how many to_currency units equal one from_currency unit.

    Fetches from poe.ninja if cache is stale or missing.
    """
    data = _get_cached_or_fetch(game, league)

    if from_currency not in data.primary_values:
        raise LookupError(f"currency not found in poe.ninja data: {from_currency}")
    if to_currency not in data.primary_values:
        raise LookupError(f"currency not found in poe.ninja data: {to_currency}")

    from_val = data.primary_values[from_currency]
    to_val = data.primary_values[to_currency]

    if to_val == 0:
        raise LookupError(f"currency {to_currency} has zero value")

    return from_val / to_val


def currency_chain(game: str) -> list[str]:
    """Return the currency downgrade chain for the given game."""
    if game == "poe1":
        return list(POE1_CHAIN)
    return list(POE2_CHAIN)


def _get_cached_or_fetch(game: str, league: str) -> CurrencyData:
    """Return cached data if fresh, otherwise fetch new data."""
    key = (game, league)
    cached = _cache.get(key)

    if cached and not cached.is_stale:
        return cached

    try:
        fresh = _fetch_currency_data(game, league)
        _cache[key] = fresh
        return fresh
    except ConnectionError:
        if cached:
            logger.warning(
                "poe.ninja fetch failed, using stale cache (age: %.0fs)",
                time.time() - cached.fetched_at,
            )
            return cached
        raise


def _fetch_currency_data(game: str, league: str) -> CurrencyData:
    """Fetch fresh exchange rate data from poe.ninja."""
    url = POE1_API_URL if game == "poe1" else POE2_API_URL

    try:
        resp = requests.get(
            url,
            params={"league": league, "type": "Currency"},
            headers={"User-Agent": _USER_AGENT},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        raise ConnectionError(f"poe.ninja request failed: {e}") from e

    data = resp.json()
    lines = data.get("lines", [])

    primary_values: dict[str, float] = {}
    for line in lines:
        currency_id = line.get("id", "")
        value = line.get("primaryValue")
        if currency_id and value is not None:
            primary_values[currency_id] = float(value)

    if not primary_values:
        logger.warning("poe.ninja returned no currency data for %s/%s", game, league)

    return CurrencyData(primary_values=primary_values, fetched_at=time.time())
