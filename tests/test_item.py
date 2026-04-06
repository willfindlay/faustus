"""Tests for item clipboard parsing."""

import textwrap

import pytest

from src.item import ItemPrice, parse_price

FULL_ITEM_TEXT = textwrap.dedent("""\
    Item Class: Helmets
    Rarity: Rare
    Brood Star
    Archdemon Crown
    --------
    Quality: +20% (augmented)
    Armour: 240 (augmented)
    Energy Shield: 49 (augmented)
    --------
    Requirements:
    Level: 75
    Str: 79 (unmet)
    Int: 79 (unmet)
    --------
    Sockets: B-B-B-R
    --------
    Item Level: 87
    --------
    -2 to Level of Socketed Support Gems (implicit)
    +2 to Level of Socketed Skill Gems (implicit)
    --------
    Socketed Gems are Supported by Level 20 Concentrated Effect
    Socketed Gems are Supported by Level 18 Hypothermia
    Socketed Gems deal 30% more Elemental Damage
    22% increased Rarity of Items found
    +48% to Cold Resistance
    23% increased Area Damage
    13% increased Effect of Cold Ailments
    +1 to Level of Socketed AoE Gems (crafted)
    10% increased Area of Effect (crafted)
    --------
    Split
    --------
    Shaper Item
    Elder Item
    --------
    Note: ~b/o 80 divine
""")


class TestParsePrice:
    def test_full_item_text(self) -> None:
        result = parse_price(FULL_ITEM_TEXT)
        assert result == ItemPrice(amount=80, currency="divine")

    def test_buyout_format(self) -> None:
        result = parse_price("Note: ~b/o 50 chaos")
        assert result == ItemPrice(amount=50, currency="chaos")

    def test_exact_price_format(self) -> None:
        result = parse_price("Note: ~price 100 exalted")
        assert result == ItemPrice(amount=100, currency="exalted")

    def test_thousands_comma(self) -> None:
        result = parse_price("Note: ~b/o 1,000 chaos")
        assert result == ItemPrice(amount=1000, currency="chaos")

    def test_thousands_dot(self) -> None:
        result = parse_price("Note: ~b/o 1.000 chaos")
        assert result == ItemPrice(amount=1000, currency="chaos")

    def test_thousands_space(self) -> None:
        result = parse_price("Note: ~b/o 1 000 chaos")
        assert result == ItemPrice(amount=1000, currency="chaos")

    def test_currency_normalized_to_lowercase(self) -> None:
        result = parse_price("Note: ~b/o 10 Divine")
        assert result is not None
        assert result.currency == "divine"

    def test_no_note_line(self) -> None:
        result = parse_price("Item Class: Helmets\nRarity: Rare\n")
        assert result is None

    def test_note_without_price(self) -> None:
        result = parse_price("Note: custom note here")
        assert result is None

    def test_empty_string(self) -> None:
        result = parse_price("")
        assert result is None

    def test_price_of_one(self) -> None:
        result = parse_price("Note: ~b/o 1 divine")
        assert result == ItemPrice(amount=1, currency="divine")

    @pytest.mark.parametrize(
        "text",
        [
            "Note: ~b/o 0 divine",
            "Note: ~b/o -5 divine",
        ],
    )
    def test_rejects_zero_or_negative(self, text: str) -> None:
        result = parse_price(text)
        assert result is None

    def test_mirror_currency(self) -> None:
        result = parse_price("Note: ~b/o 2 mirror")
        assert result == ItemPrice(amount=2, currency="mirror")
