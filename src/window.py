"""Focused window detection for PoE via Win32 API."""

import ctypes
import logging

logger = logging.getLogger(__name__)

_user32 = ctypes.windll.user32  # type: ignore[attr-defined]

_TITLE_TO_GAME: dict[str, str] = {
    "Path of Exile": "poe1",
    "Path of Exile 2": "poe2",
}


def get_focused_game() -> str | None:
    """Check if a Path of Exile window is the current foreground window.

    Returns "poe1", "poe2", or None.
    """
    try:
        hwnd = _user32.GetForegroundWindow()
        buf = ctypes.create_unicode_buffer(256)
        _user32.GetWindowTextW(hwnd, buf, 256)
        title = buf.value
        game = _TITLE_TO_GAME.get(title)
        if game:
            logger.debug("Detected focused game: %s (title: %s)", game, title)
        return game
    except OSError as e:
        logger.debug("Window detection failed: %s", e)
        return None
