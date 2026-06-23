"""Tests for configuration loading and validation."""

import textwrap
from pathlib import Path

import pytest

from src.config import Config, TimingConfig, load_config


class TestTimingConfig:
    def test_defaults(self) -> None:
        t = TimingConfig()
        assert t.post_copy_delay == 0.25
        assert t.post_rightclick_delay == 0.3
        assert t.post_tab_delay == 0.6
        assert t.type_interval == 0.05
        assert t.action_delay_min == 0.1
        assert t.action_delay_max == 0.25

    def test_custom_values(self) -> None:
        t = TimingConfig(post_copy_delay=0.5, type_interval=0.1)
        assert t.post_copy_delay == 0.5
        assert t.type_interval == 0.1

    @pytest.mark.parametrize(
        "field_name",
        [
            "post_copy_delay",
            "post_rightclick_delay",
            "post_tab_delay",
            "type_interval",
            "action_delay_min",
            "action_delay_max",
        ],
    )
    def test_rejects_too_low(self, field_name: str) -> None:
        with pytest.raises(ValueError, match=field_name):
            TimingConfig(**{field_name: 0.01})

    @pytest.mark.parametrize(
        "field_name",
        [
            "post_copy_delay",
            "post_rightclick_delay",
            "post_tab_delay",
            "type_interval",
            "action_delay_min",
            "action_delay_max",
        ],
    )
    def test_rejects_too_high(self, field_name: str) -> None:
        with pytest.raises(ValueError, match=field_name):
            TimingConfig(**{field_name: 11.0})

    def test_rejects_min_gt_max(self) -> None:
        with pytest.raises(ValueError, match="action_delay_min"):
            TimingConfig(action_delay_min=0.5, action_delay_max=0.1)


class TestConfig:
    def test_defaults(self) -> None:
        c = Config()
        assert c.poe1_league == "Mirage"
        assert c.poe2_league == "Runes of Aldur"
        assert c.discount == 0.85
        assert c.hotkey == "f2"
        assert isinstance(c.timing, TimingConfig)

    def test_custom_discount(self) -> None:
        c = Config(discount=0.5)
        assert c.discount == 0.5

    @pytest.mark.parametrize("discount", [0.0, 1.0, -0.1, 1.5, 2.0])
    def test_rejects_invalid_discount(self, discount: float) -> None:
        with pytest.raises(ValueError, match="discount"):
            Config(discount=discount)

    def test_rejects_empty_poe1_league(self) -> None:
        with pytest.raises(ValueError, match="poe1_league"):
            Config(poe1_league="")

    def test_rejects_empty_poe2_league(self) -> None:
        with pytest.raises(ValueError, match="poe2_league"):
            Config(poe2_league="")

    def test_rejects_empty_hotkey(self) -> None:
        with pytest.raises(ValueError, match="hotkey"):
            Config(hotkey="")

    def test_accepts_modifier_hotkey(self) -> None:
        c = Config(hotkey="ctrl+shift+s")
        assert c.hotkey == "ctrl+shift+s"

    def test_rejects_invalid_modifier(self) -> None:
        with pytest.raises(ValueError, match="invalid modifier"):
            Config(hotkey="meta+s")


class TestLoadConfig:
    def test_loads_valid_config(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text(textwrap.dedent("""\
            poe1_league: "Mirage"
            poe2_league: "Vaal"
            discount: 0.9
            hotkey: "f3"
            timing:
              post_copy_delay: 0.3
        """))
        c = load_config(cfg_file)
        assert c.poe1_league == "Mirage"
        assert c.discount == 0.9
        assert c.hotkey == "f3"
        assert c.timing.post_copy_delay == 0.3
        assert c.timing.post_rightclick_delay == 0.3  # default

    def test_loads_minimal_config(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text("{}")
        c = load_config(cfg_file)
        assert c.discount == 0.85

    def test_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            load_config(tmp_path / "nonexistent.yaml")

    def test_invalid_yaml_type(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text("just a string")
        with pytest.raises(ValueError, match="YAML mapping"):
            load_config(cfg_file)

    def test_invalid_timing_type(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text("timing: 42")
        with pytest.raises(ValueError, match="timing must be a mapping"):
            load_config(cfg_file)
