"""Keyboard and mouse simulation for PoE item repricing."""

import logging
import random
import time
from typing import Any

from src.config import TimingConfig

logger = logging.getLogger(__name__)

# Shortest unique prefixes for currency dropdown selection
POE1_PREFIXES: dict[str, str] = {"mirror": "m", "divine": "d", "chaos": "c"}
POE2_PREFIXES: dict[str, str] = {
    "mirror": "m",
    "divine": "d",
    "chaos": "c",
    "exalted": "e",
}


def _get_pyautogui() -> Any:
    import pyautogui

    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.1
    return pyautogui


def _get_pyperclip() -> Any:
    import pyperclip

    return pyperclip


def _random_delay(min_val: float, max_val: float) -> None:
    """Sleep for a random duration within the given range."""
    time.sleep(random.uniform(min_val, max_val))


def copy_item_text(timing: TimingConfig) -> str:
    """Press Ctrl+C and return clipboard contents."""
    pyautogui = _get_pyautogui()
    pyperclip = _get_pyperclip()

    pyautogui.hotkey("ctrl", "c")
    time.sleep(timing.post_copy_delay)
    return pyperclip.paste()


def reprice_item(
    new_amount: int,
    new_currency: str,
    old_currency: str,
    game: str,
    timing: TimingConfig,
) -> None:
    """Execute the reprice sequence on the currently hovered item."""
    pyautogui = _get_pyautogui()
    prefixes = POE1_PREFIXES if game == "poe1" else POE2_PREFIXES

    # Right-click to open price dialog
    pyautogui.rightClick()
    time.sleep(timing.post_rightclick_delay)

    # Select all in price field and type new price
    pyautogui.hotkey("ctrl", "a")
    _random_delay(timing.action_delay_min, timing.action_delay_max)
    pyautogui.typewrite(str(new_amount), interval=timing.type_interval)
    _random_delay(timing.action_delay_min, timing.action_delay_max)

    # If currency changed, Tab to dropdown and type prefix
    if new_currency != old_currency:
        pyautogui.press("tab")
        time.sleep(timing.post_tab_delay)

        prefix = prefixes.get(new_currency)
        if prefix:
            pyautogui.typewrite(prefix, interval=timing.type_interval)
            _random_delay(timing.action_delay_min, timing.action_delay_max)
            pyautogui.press("enter")  # confirm dropdown selection
            _random_delay(timing.action_delay_min, timing.action_delay_max)

    # Confirm dialog
    pyautogui.press("enter")


def move_to_inventory(timing: TimingConfig) -> None:
    """Ctrl+left-click the hovered item to move it to inventory."""
    pyautogui = _get_pyautogui()

    pyautogui.keyDown("ctrl")
    _random_delay(timing.action_delay_min, timing.action_delay_max)
    pyautogui.click()
    _random_delay(timing.action_delay_min, timing.action_delay_max)
    pyautogui.keyUp("ctrl")
