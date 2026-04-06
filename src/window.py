"""Focused window detection for PoE via PowerShell on WSL2/Windows."""

import logging
import subprocess

logger = logging.getLogger(__name__)

_PS_CMD = [
    "powershell.exe",
    "-NoProfile",
    "-Command",
    (
        "Add-Type @'\n"
        "using System;\n"
        "using System.Runtime.InteropServices;\n"
        "using System.Text;\n"
        "public class FG {\n"
        '    [DllImport("user32.dll")]\n'
        "    public static extern IntPtr GetForegroundWindow();\n"
        '    [DllImport("user32.dll", CharSet=CharSet.Unicode)]\n'
        "    public static extern int GetWindowText("
        "IntPtr hWnd, StringBuilder sb, int count);\n"
        "}\n"
        "'@;\n"
        "$sb = New-Object System.Text.StringBuilder 256;\n"
        "[void][FG]::GetWindowText("
        "[FG]::GetForegroundWindow(), $sb, 256);\n"
        "$sb.ToString()"
    ),
]

_TITLE_TO_GAME: dict[str, str] = {
    "Path of Exile": "poe1",
    "Path of Exile 2": "poe2",
}


def get_focused_game() -> str | None:
    """Check if a Path of Exile window is the current foreground window.

    Returns "poe1", "poe2", or None.
    """
    try:
        result = subprocess.run(
            _PS_CMD,
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        title = result.stdout.strip()
        game = _TITLE_TO_GAME.get(title)
        if game:
            logger.debug("Detected focused game: %s (title: %s)", game, title)
        return game
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as e:
        logger.debug("Window detection failed: %s", e)
        return None
