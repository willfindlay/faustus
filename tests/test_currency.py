"""Tests for poe.ninja exchange rate fetching and caching."""

import time
from unittest.mock import MagicMock, patch

import pytest
import requests

from src.currency import (
    CACHE_TTL,
    CurrencyData,
    _cache,
    _fetch_currency_data,
    currency_chain,
    get_exchange_rate,
)

MOCK_RESPONSE_JSON = {
    "lines": [
        {"id": "chaos", "primaryValue": 1.0},
        {"id": "divine", "primaryValue": 368.0},
        {"id": "mirror", "primaryValue": 341906.0},
        {"id": "exalted", "primaryValue": 1.69},
    ],
    "core": {"primary": "chaos"},
}


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    _cache.clear()


def _mock_response(json_data: dict) -> MagicMock:  # type: ignore[type-arg]
    resp = MagicMock()
    resp.json.return_value = json_data
    resp.raise_for_status.return_value = None
    return resp


class TestCurrencyChain:
    def test_poe1_chain(self) -> None:
        assert currency_chain("poe1") == ["mirror", "divine", "chaos"]

    def test_poe2_chain(self) -> None:
        assert currency_chain("poe2") == ["mirror", "divine", "chaos", "exalted"]


class TestGetExchangeRate:
    @patch("src.currency.requests.get")
    def test_divine_to_chaos(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(MOCK_RESPONSE_JSON)
        rate = get_exchange_rate("poe1", "Mirage", "divine", "chaos")
        assert rate == 368.0

    @patch("src.currency.requests.get")
    def test_mirror_to_divine(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(MOCK_RESPONSE_JSON)
        rate = get_exchange_rate("poe1", "Mirage", "mirror", "divine")
        assert abs(rate - 341906.0 / 368.0) < 0.01

    @patch("src.currency.requests.get")
    def test_unknown_currency_raises(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(MOCK_RESPONSE_JSON)
        with pytest.raises(LookupError, match="not found"):
            get_exchange_rate("poe1", "Mirage", "alchemy", "chaos")

    @patch("src.currency.requests.get")
    def test_uses_cache_on_second_call(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(MOCK_RESPONSE_JSON)
        get_exchange_rate("poe1", "Mirage", "divine", "chaos")
        get_exchange_rate("poe1", "Mirage", "divine", "chaos")
        assert mock_get.call_count == 1

    @patch("src.currency.requests.get")
    def test_refetches_after_ttl(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(MOCK_RESPONSE_JSON)
        get_exchange_rate("poe1", "Mirage", "divine", "chaos")

        # Expire the cache
        _cache[("poe1", "Mirage")].fetched_at = time.time() - CACHE_TTL - 1

        get_exchange_rate("poe1", "Mirage", "divine", "chaos")
        assert mock_get.call_count == 2


class TestFetchFailure:
    @patch("src.currency.requests.get")
    def test_uses_stale_cache_on_failure(self, mock_get: MagicMock) -> None:
        # Populate cache
        mock_get.return_value = _mock_response(MOCK_RESPONSE_JSON)
        get_exchange_rate("poe1", "Mirage", "divine", "chaos")

        # Expire and fail
        _cache[("poe1", "Mirage")].fetched_at = time.time() - CACHE_TTL - 1
        mock_get.side_effect = requests.RequestException("network error")

        rate = get_exchange_rate("poe1", "Mirage", "divine", "chaos")
        assert rate == 368.0

    @patch("src.currency.requests.get")
    def test_raises_without_cache(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = requests.RequestException("network error")
        with pytest.raises(ConnectionError):
            get_exchange_rate("poe1", "Mirage", "divine", "chaos")


class TestFetchCurrencyData:
    @patch("src.currency.requests.get")
    def test_parses_response(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response(MOCK_RESPONSE_JSON)
        data = _fetch_currency_data("poe1", "Mirage")
        assert data.primary_values["divine"] == 368.0
        assert data.primary_values["chaos"] == 1.0
        assert data.fetched_at > 0

    @patch("src.currency.requests.get")
    def test_empty_lines(self, mock_get: MagicMock) -> None:
        mock_get.return_value = _mock_response({"lines": [], "core": {}})
        data = _fetch_currency_data("poe2", "Vaal")
        assert data.primary_values == {}


class TestCurrencyData:
    def test_is_stale_fresh(self) -> None:
        data = CurrencyData(primary_values={}, fetched_at=time.time())
        assert not data.is_stale

    def test_is_stale_expired(self) -> None:
        data = CurrencyData(primary_values={}, fetched_at=time.time() - CACHE_TTL - 1)
        assert data.is_stale
