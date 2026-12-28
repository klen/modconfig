"""Tests for environment loading."""

import logging

import pytest

from modconfig import Config


def test_env_is_not_loaded_on_init(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MODCONFIG_TEST_VALUE", "from-env")
    cfg = Config(MODCONFIG_TEST_VALUE="initial")
    assert cfg.MODCONFIG_TEST_VALUE == "initial"


def test_update_from_env_parses_json_types(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MC_TEST_INT", "42")
    monkeypatch.setenv("MC_TEST_FLOAT", "2.5")
    monkeypatch.setenv("MC_TEST_BOOL", "false")
    monkeypatch.setenv("MC_TEST_LIST", "[1, 2]")
    monkeypatch.setenv("MC_TEST_DICT", '{"a": 1}')
    monkeypatch.setenv("MC_TEST_STR", "plain")
    monkeypatch.setenv("MC_TEST_EMPTY", "")
    monkeypatch.setenv("MC_TEST_NULL", "null")
    cfg = Config(
        MC_TEST_INT=0,
        MC_TEST_FLOAT=1.0,
        MC_TEST_BOOL=False,
        MC_TEST_LIST=[],
        MC_TEST_DICT={},
        MC_TEST_STR="old",
        MC_TEST_EMPTY="old",
        MC_TEST_NULL="old",
    )
    cfg.update_from_env()
    assert cfg.MC_TEST_INT == 42
    assert cfg.MC_TEST_FLOAT == 2.5
    assert cfg.MC_TEST_BOOL is False
    assert cfg.MC_TEST_LIST == [1, 2]
    assert cfg.MC_TEST_DICT == {"a": 1}
    assert cfg.MC_TEST_STR == "plain"
    assert cfg.MC_TEST_EMPTY == ""
    assert cfg.MC_TEST_NULL is None


def test_update_from_env_is_case_insensitive(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("mc_test_lower", "value")
    cfg = Config(MC_TEST_LOWER="old")
    cfg.update_from_env()
    assert cfg.MC_TEST_LOWER == "value"


def test_update_from_env_ignores_unknown_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MC_TEST_UNKNOWN", "value")
    cfg = Config(MC_TEST_KNOWN="old")
    cfg.update_from_env()
    assert cfg.get("MC_TEST_UNKNOWN") is None


def test_update_from_env_prefix_filters_and_strips(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_SECRET", "from-env")
    monkeypatch.setenv("APP_COUNT", "10")
    monkeypatch.setenv("APP_UNKNOWN", "x")
    monkeypatch.setenv("OTHER_COUNT", "20")
    cfg = Config(SECRET="old", COUNT=1)
    cfg.update_from_env(prefix="app_")
    assert cfg.SECRET == "from-env"
    assert cfg.COUNT == 10
    assert cfg.get("APP_UNKNOWN") is None
    assert cfg.get("OTHER_COUNT") is None


def test_update_from_env_prefix_leaving_empty_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_", "value")
    cfg = Config()
    cfg.update_from_env(prefix="APP_")
    assert list(cfg) == []


def test_update_from_env_none_prefix_reads_all(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MC_TEST_VALUE", "from-env")
    cfg = Config(MC_TEST_VALUE="initial")
    cfg.update_from_env(prefix=None)
    assert cfg.MC_TEST_VALUE == "from-env"


def test_update_from_env_twice(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = Config(MC_TEST_VALUE="initial")
    monkeypatch.setenv("MC_TEST_VALUE", "first")
    cfg.update_from_env()
    assert cfg.MC_TEST_VALUE == "first"
    monkeypatch.setenv("MC_TEST_VALUE", "second")
    cfg.update_from_env()
    assert cfg.MC_TEST_VALUE == "second"


def test_update_from_env_invalid_value_is_logged(
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level(logging.WARNING, logger="modconfig")
    monkeypatch.setenv("MC_TEST_INT", "not-an-int")
    cfg = Config(MC_TEST_INT=5)
    cfg.update_from_env()
    assert cfg.MC_TEST_INT == 5
    assert "Ignored invalid configuration value given for MC_TEST_INT" in caplog.text
