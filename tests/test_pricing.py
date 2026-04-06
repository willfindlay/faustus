"""Tests for discount calculation and currency conversion."""

from src.pricing import Action, PriceResult, compute_new_price

POE1_CHAIN = ["mirror", "divine", "chaos"]
POE2_CHAIN = ["mirror", "divine", "chaos", "exalted"]

# Simple rate lookup: 1 mirror = 800 divine, 1 divine = 200 chaos
# For PoE2: 1 mirror = 800 divine, 1 divine = 150 chaos, 1 chaos = 10 exalted
RATES = {
    ("mirror", "divine"): 800.0,
    ("divine", "chaos"): 200.0,
    ("divine", "exalted"): 150.0,
    ("chaos", "exalted"): 10.0,
}


def mock_rate(from_cur: str, to_cur: str) -> float:
    return RATES[(from_cur, to_cur)]


class TestSameCurrencyDiscount:
    def test_basic_discount(self) -> None:
        result = compute_new_price(100, "divine", 0.85, POE1_CHAIN, mock_rate)
        assert result == PriceResult(Action.REPRICE, 85, "divine")

    def test_floor_rounding(self) -> None:
        result = compute_new_price(3, "divine", 0.85, POE1_CHAIN, mock_rate)
        # floor(3 * 0.85) = floor(2.55) = 2
        assert result == PriceResult(Action.REPRICE, 2, "divine")

    def test_small_price(self) -> None:
        result = compute_new_price(2, "divine", 0.85, POE1_CHAIN, mock_rate)
        # floor(2 * 0.85) = floor(1.7) = 1
        assert result == PriceResult(Action.REPRICE, 1, "divine")

    def test_large_price(self) -> None:
        result = compute_new_price(1000, "divine", 0.85, POE1_CHAIN, mock_rate)
        assert result == PriceResult(Action.REPRICE, 850, "divine")


class TestForceProgress:
    def test_discount_near_one(self) -> None:
        # floor(2 * 0.99) = floor(1.98) = 1, which != 2, so no force needed
        result = compute_new_price(2, "divine", 0.99, POE1_CHAIN, mock_rate)
        assert result == PriceResult(Action.REPRICE, 1, "divine")

    def test_force_progress_when_stuck(self) -> None:
        # floor(1 * 0.99) = 0, triggers conversion
        # converted_full = floor(1 * 200) = 200, discounted = floor(200 * 0.99) = 198
        result = compute_new_price(1, "divine", 0.99, POE1_CHAIN, mock_rate)
        assert result == PriceResult(Action.REPRICE, 198, "chaos")


class TestCurrencyConversion:
    def test_divine_to_chaos(self) -> None:
        # floor(1 * 0.85) = 0, convert: floor(1 * 200) = 200, floor(200 * 0.85) = 170
        result = compute_new_price(1, "divine", 0.85, POE1_CHAIN, mock_rate)
        assert result == PriceResult(Action.REPRICE, 170, "chaos")

    def test_mirror_to_divine(self) -> None:
        # floor(1 * 0.85) = 0, convert: floor(1 * 800) = 800, floor(800 * 0.85) = 680
        result = compute_new_price(1, "mirror", 0.85, POE1_CHAIN, mock_rate)
        assert result == PriceResult(Action.REPRICE, 680, "divine")

    def test_poe2_chaos_to_exalted(self) -> None:
        # floor(1 * 0.85) = 0, convert: floor(1 * 10) = 10, floor(10 * 0.85) = 8
        result = compute_new_price(1, "chaos", 0.85, POE2_CHAIN, mock_rate)
        assert result == PriceResult(Action.REPRICE, 8, "exalted")


class TestMoveToInventory:
    def test_lowest_currency_poe1(self) -> None:
        # chaos is lowest in poe1 chain, price 1, floor(1*0.85)=0, no next currency
        result = compute_new_price(1, "chaos", 0.85, POE1_CHAIN, mock_rate)
        assert result.action == Action.MOVE_TO_INVENTORY

    def test_lowest_currency_poe2(self) -> None:
        # exalted is lowest in poe2 chain
        result = compute_new_price(1, "exalted", 0.85, POE2_CHAIN, mock_rate)
        assert result.action == Action.MOVE_TO_INVENTORY

    def test_unknown_currency(self) -> None:
        result = compute_new_price(1, "alchemy", 0.85, POE1_CHAIN, mock_rate)
        assert result.action == Action.MOVE_TO_INVENTORY

    def test_conversion_yields_zero(self) -> None:
        # Rate so low that conversion still gives < 1
        def low_rate(f: str, t: str) -> float:
            return 0.5

        result = compute_new_price(1, "divine", 0.85, POE1_CHAIN, low_rate)
        assert result.action == Action.MOVE_TO_INVENTORY
