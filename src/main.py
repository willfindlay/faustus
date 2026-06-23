"""Entry point for the faustus repricing daemon."""

import argparse
import logging
import os
import sys
import threading

from pynput.keyboard import GlobalHotKeys

from src.config import VALID_MODIFIERS, Config, load_config
from src.currency import currency_chain, get_exchange_rate
from src.input import copy_item_text, move_to_inventory, reprice_item
from src.item import parse_price
from src.pricing import Action, compute_new_price
from src.window import get_focused_game

logger = logging.getLogger(__name__)


def config_hotkey_to_pynput(hotkey: str) -> str:
    """Convert a config hotkey string to pynput GlobalHotKeys format."""
    parts = hotkey.lower().strip().split("+")
    converted = []
    for i, part in enumerate(parts):
        is_modifier = part in VALID_MODIFIERS
        is_function_key = len(part) > 1
        if is_modifier or (i == len(parts) - 1 and is_function_key):
            converted.append(f"<{part}>")
        else:
            converted.append(part)
    return "+".join(converted)


def _handle_reprice(config: Config) -> None:
    """Execute the full single-keypress reprice flow."""
    game = get_focused_game()
    if game is None:
        logger.debug("PoE not focused, ignoring.")
        return

    league = config.poe1_league if game == "poe1" else config.poe2_league

    try:
        clipboard_text = copy_item_text(config.timing)
    except Exception:
        logger.exception("Failed to copy item text.")
        return

    item_price = parse_price(clipboard_text)
    if item_price is None:
        logger.warning("No price found in clipboard text.")
        return

    logger.info("Current: %d %s", item_price.amount, item_price.currency)

    chain = currency_chain(game)

    def get_rate(from_cur: str, to_cur: str) -> float:
        return get_exchange_rate(game, league, from_cur, to_cur)

    try:
        result = compute_new_price(
            amount=item_price.amount,
            currency=item_price.currency,
            discount=config.discount,
            chain=chain,
            get_rate=get_rate,
        )
    except (LookupError, ConnectionError) as e:
        logger.error("Price calculation failed: %s", e)
        return

    if result.action == Action.MOVE_TO_INVENTORY:
        logger.info("Cannot reduce further. Moving to inventory.")
        move_to_inventory(config.timing)
    else:
        logger.info(
            "Repricing: %d %s -> %d %s",
            item_price.amount,
            item_price.currency,
            result.new_amount,
            result.new_currency,
        )
        reprice_item(
            new_amount=result.new_amount,
            new_currency=result.new_currency,
            old_currency=item_price.currency,
            game=game,
            timing=config.timing,
        )


def _print_banner(config: Config) -> None:
    """Print a startup summary."""
    print("=" * 50)
    print("faustus - PoE Item Repricing Daemon")
    print("=" * 50)
    print(f"  PoE1 league  : {config.poe1_league}")
    print(f"  PoE2 league  : {config.poe2_league}")
    print(f"  Discount     : {config.discount:.0%} of original")
    print(f"  Hotkey       : {config.hotkey.upper()}")
    print(f"  PoE1 chain   : {' -> '.join(currency_chain('poe1'))}")
    print(f"  PoE2 chain   : {' -> '.join(currency_chain('poe2'))}")
    print("=" * 50)


def main() -> int:
    """Run the faustus repricing daemon."""
    parser = argparse.ArgumentParser(description="PoE item repricing daemon")
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to config file (default: config.yaml)",
    )
    args = parser.parse_args()

    log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    try:
        config = load_config(args.config)
    except (FileNotFoundError, ValueError) as e:
        print(f"Config error: {e}", file=sys.stderr)
        return 1

    _print_banner(config)

    # Pre-warm currency cache
    for game, league in [
        ("poe1", config.poe1_league),
        ("poe2", config.poe2_league),
    ]:
        chain = currency_chain(game)
        try:
            get_exchange_rate(game, league, chain[0], chain[-1])
        except (ConnectionError, LookupError) as e:
            logger.warning("Could not fetch %s rates: %s (will retry later)", game, e)
            continue
        logger.info("Cached %s exchange rates (%s).", game, league)
        print(f"  {game.upper()} rates ({league}):")
        for from_cur, to_cur in zip(chain, chain[1:]):
            try:
                rate = get_exchange_rate(game, league, from_cur, to_cur)
                print(f"    1 {from_cur} = {rate:.2f} {to_cur}")
            except (ConnectionError, LookupError) as e:
                print(f"    1 {from_cur} -> {to_cur}: unavailable ({e})")
    print("=" * 50)

    trigger_event = threading.Event()

    def on_trigger() -> None:
        trigger_event.set()

    pynput_key = config_hotkey_to_pynput(config.hotkey)
    hotkeys = GlobalHotKeys({pynput_key: on_trigger})
    hotkeys.daemon = True
    hotkeys.start()

    try:
        while True:
            print(
                f"\nPress {config.hotkey.upper()} over a priced item to reprice, "
                "Ctrl+C to exit."
            )
            trigger_event.wait()
            trigger_event.clear()
            _handle_reprice(config)
    except KeyboardInterrupt:
        print("\nExiting.")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
