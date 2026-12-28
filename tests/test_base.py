"""Tests for the Config base API."""

import logging

import pytest

import modconfig
from modconfig import Config


def test_package_metadata() -> None:
    assert isinstance(modconfig.__version__, str)
    assert modconfig.__license__ == "MIT"
    assert modconfig.__all__ == ("Config", "generate_config", "logger")


def test_init_with_options() -> None:
    cfg = Config(OPTION=42, flag="value")
    assert cfg
    assert cfg.OPTION == 42
    assert cfg.FLAG == "value"
    assert cfg.option == 42
    assert cfg.flag == "value"


def test_attribute_and_item_access() -> None:
    cfg = Config(OPTION=42)
    assert cfg.OPTION == 42
    assert cfg.Option == 42
    assert cfg["OPTION"] == 42
    assert cfg["option"] == 42
    assert cfg.get("OPTION") == 42
    assert cfg.get("option", "default") == 42
    assert cfg.get("UNKNOWN") is None
    assert cfg.get("UNKNOWN", True) is True


def test_missing_option_errors() -> None:
    cfg = Config(OPTION=1)
    with pytest.raises(AttributeError, match="Invalid option: UNKNOWN"):
        _ = cfg.UNKNOWN
    with pytest.raises(KeyError):
        _ = cfg["UNKNOWN"]


def test_iteration_and_strings() -> None:
    cfg = Config(FIRST=1, SECOND="two")
    assert list(cfg) == [("FIRST", 1), ("SECOND", "two")]
    assert dict(cfg) == {"FIRST": 1, "SECOND": "two"}
    assert str(cfg) == "{'FIRST': 1, 'SECOND': 'two'}"
    assert repr(cfg) == "<Config {'FIRST': 1, 'SECOND': 'two'}>"


def test_iteration_reflects_updates() -> None:
    cfg = Config(FIRST=1)
    cfg.update(SECOND=2)
    assert list(cfg) == [("FIRST", 1), ("SECOND", 2)]


def test_update_applies_overrides_and_new_options() -> None:
    cfg = Config(OPTION=42)
    cfg.update(OPTION=43, NEW="value")
    assert cfg.OPTION == 43
    assert cfg.NEW == "value"
    assert cfg.get("OPTION") == 43


def test_update_keeps_declared_type() -> None:
    cfg = Config(COUNT=1)
    cfg.update(COUNT="7")
    assert cfg.COUNT == 7
    cfg.update(COUNT=-2)
    assert cfg.COUNT == -2


def test_update_invalid_value_is_logged_and_ignored(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger="modconfig")
    cfg = Config(COUNT=5)
    cfg.update(COUNT="not-a-number")
    assert cfg.COUNT == 5
    assert "Ignored invalid configuration value given for COUNT" in caplog.text
