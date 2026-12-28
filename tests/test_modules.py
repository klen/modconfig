"""Tests for loading configuration modules."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from modconfig import Config

if TYPE_CHECKING:
    from .conftest import ModuleFactory


def test_module_object() -> None:
    from example import tests

    cfg = Config(tests)
    assert cfg.ENV == "tests"
    assert cfg.SECRET == "unsecure"
    assert cfg.LIMIT is None
    assert cfg.API_TOKEN_EXPIRE


def test_import_path_and_keyword_override() -> None:
    cfg = Config("example.tests", API_KEY="redefined")
    assert cfg.ENV == "tests"
    assert cfg.API_KEY == "redefined"


def test_empty_and_missing_modules_fall_back() -> None:
    cfg = Config("", "example.unknown", "example.tests", "example.production")
    assert cfg.ENV == "tests"


def test_first_available_module_wins_without_merging() -> None:
    cfg = Config("example.tests", "example.production")
    assert cfg.ENV == "tests"
    assert cfg.SECRET == "unsecure"


def test_update_from_module_returns_module_name() -> None:
    cfg = Config()
    assert cfg.update_from_module() is None
    assert cfg.update_from_module("example.unknown") is None
    assert (
        cfg.update_from_module(
            "example.unknown",
            "example.tests",
            "example.production",
        )
        == "example.tests"
    )
    assert cfg.ENV == "tests"


def test_update_from_module_exist_only() -> None:
    cfg = Config(SECRET="keep")
    cfg.update_from_module("example.tests", exist_only=True)
    assert cfg.SECRET == "unsecure"
    assert cfg.get("ENV") is None


def test_update_from_modules_is_deprecated_alias() -> None:
    cfg = Config(SECRET="keep")
    with pytest.warns(DeprecationWarning, match="update_from_modules"):
        mod = cfg.update_from_modules("example.tests", exist_only=True)
    assert mod == "example.tests"
    assert cfg.SECRET == "unsecure"
    assert cfg.get("ENV") is None


def test_env_module_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MODCONFIG", "example.production")
    cfg = Config("ENV:MODCONFIG", "example.tests")
    assert cfg.ENV == "production"
    assert cfg.DATABASE["host"] == "db.com"


def test_missing_env_module_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MODCONFIG_MISSING", raising=False)
    cfg = Config("env:MODCONFIG_MISSING", "example.tests")
    assert cfg.ENV == "tests"


def test_env_module_with_empty_path_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MODCONFIG_EMPTY", "")
    cfg = Config("env:MODCONFIG_EMPTY", "example.tests")
    assert cfg.ENV == "tests"


def test_env_module_with_invalid_path_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MODCONFIG_INVALID", "example.unknown")
    cfg = Config("env:MODCONFIG_INVALID", "example.tests")
    assert cfg.ENV == "tests"


def test_module_filtering_and_private_options(
    module_factory: ModuleFactory,
) -> None:
    name = module_factory(
        """
        from __future__ import annotations
        from typing import Any
        import os

        VALUE = 1
        lowercase = 2
        _PRIVATE = 3

        class Excluded:
            VALUE = 4

        def func():
            return "ok"

        builtin_alias = len
        """,
    )
    cfg = Config(name)
    assert cfg.VALUE == 1
    assert cfg.LOWERCASE == 2
    assert cfg.FUNC() == "ok"
    assert cfg.get("PRIVATE") is None
    assert cfg.get("EXCLUDED") is None
    assert cfg.get("OS") is None
    assert cfg.get("BUILTIN_ALIAS") is None
    assert cfg.get("ANY") is None
    assert cfg.get("ANNOTATIONS") is None


def test_module_annotations_convert_values(
    module_factory: ModuleFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    name = module_factory(
        """
        from __future__ import annotations

        LIMIT: int = 1
        RATIO: float = 1.0
        FLAG: bool = False
        TEXT: str = "initial"
        ITEMS: list = []
        MAPPING: dict = {}
        TUPLE: tuple = ()
        """,
    )
    monkeypatch.setenv("LIMIT", "42")
    monkeypatch.setenv("RATIO", "2.5")
    monkeypatch.setenv("FLAG", "true")
    monkeypatch.setenv("TEXT", "updated")
    monkeypatch.setenv("ITEMS", "[1, 2, 3]")
    monkeypatch.setenv("MAPPING", '{"a": 1}')
    monkeypatch.setenv("TUPLE", "[4, 5]")
    cfg = Config(name)
    assert cfg.LIMIT == 1
    cfg.update_from_env()
    assert cfg.LIMIT == 42
    assert cfg.RATIO == 2.5
    assert cfg.FLAG is True
    assert cfg.TEXT == "updated"
    assert cfg.ITEMS == [1, 2, 3]
    assert cfg.MAPPING == {"a": 1}
    assert cfg.TUPLE == (4, 5)
