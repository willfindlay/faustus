"""Configuration loading and validation for faustus."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

VALID_MODIFIERS = {"ctrl", "shift", "alt", "cmd"}


@dataclass
class TimingConfig:
    """Timing configuration for human-like delays between actions."""

    post_copy_delay: float = 0.25
    post_rightclick_delay: float = 0.3
    post_tab_delay: float = 0.6
    type_interval: float = 0.05
    action_delay_min: float = 0.1
    action_delay_max: float = 0.25

    def __post_init__(self) -> None:
        for name in (
            "post_copy_delay",
            "post_rightclick_delay",
            "post_tab_delay",
            "type_interval",
            "action_delay_min",
            "action_delay_max",
        ):
            val = getattr(self, name)
            if not isinstance(val, (int, float)) or val < 0.05 or val > 10.0:
                raise ValueError(f"{name} must be between 0.05 and 10.0, got {val}")

        if self.action_delay_min > self.action_delay_max:
            raise ValueError(
                f"action_delay_min ({self.action_delay_min}) "
                f"must be <= action_delay_max ({self.action_delay_max})"
            )


@dataclass
class Config:
    """Top-level configuration for faustus."""

    poe1_league: str = "Mirage"
    poe2_league: str = "Runes of Aldur"
    discount: float = 0.85
    hotkey: str = "f2"
    timing: TimingConfig = field(default_factory=TimingConfig)

    def __post_init__(self) -> None:
        if not self.poe1_league or not self.poe1_league.strip():
            raise ValueError("poe1_league must be non-empty")
        if not self.poe2_league or not self.poe2_league.strip():
            raise ValueError("poe2_league must be non-empty")

        if (
            not isinstance(self.discount, (int, float))
            or self.discount <= 0.0
            or self.discount >= 1.0
        ):
            raise ValueError(
                f"discount must be between 0.0 and 1.0 exclusive, got {self.discount}"
            )

        _validate_hotkey(self.hotkey, "hotkey")


def _validate_hotkey(hotkey: str, field_name: str) -> None:
    """Validate a hotkey string like 'f2' or 'ctrl+shift+s'."""
    if not hotkey or not hotkey.strip():
        raise ValueError(f"{field_name} must be non-empty")

    parts = hotkey.lower().strip().split("+")
    if not parts:
        raise ValueError(f"{field_name} must have at least one key")

    key = parts[-1]
    modifiers = parts[:-1]

    if not key:
        raise ValueError(f"{field_name} has an empty key component")

    for mod in modifiers:
        if mod not in VALID_MODIFIERS:
            raise ValueError(
                f"{field_name} has invalid modifier '{mod}', "
                f"valid modifiers: {VALID_MODIFIERS}"
            )


def load_config(path: str | Path) -> Config:
    """Load and validate configuration from a YAML file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path) as f:
        raw: Any = yaml.safe_load(f)

    if not isinstance(raw, dict):
        raise ValueError(
            f"Config file must contain a YAML mapping, got {type(raw).__name__}"
        )

    timing_raw = raw.pop("timing", {})
    if not isinstance(timing_raw, dict):
        raise ValueError(f"timing must be a mapping, got {type(timing_raw).__name__}")

    timing = TimingConfig(**timing_raw)
    return Config(timing=timing, **raw)
