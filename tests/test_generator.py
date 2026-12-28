"""Tests for typed config generation."""

from __future__ import annotations

import sys
import warnings
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any, Literal, get_type_hints

import pytest

from modconfig import Config, generate_config

if TYPE_CHECKING:
    from .conftest import ModuleFactory


def _exec_source(source: str) -> ModuleType:
    module = ModuleType("generated_config")
    sys.modules[module.__name__] = module
    exec(compile(source, "<generated>", "exec"), module.__dict__)  # noqa: S102
    return module


def test_generate_config_from_first_module() -> None:
    source = generate_config("example.unknown", "example.tests")
    assert "class TypedConfig(Config):" in source
    assert "from pathlib import Path" in source

    module = _exec_source(source)
    try:
        typed_config = module.TypedConfig
        assert issubclass(typed_config, Config)
        hints = get_type_hints(typed_config)
        assert hints["ENV"] is str
        assert hints["LIMIT"] is float
        assert hints["API_KEY"] is str
        assert hints["APP_DIR"] is Path
        cfg = typed_config("example.tests")
        assert cfg.ENV == "tests"
    finally:
        sys.modules.pop(module.__name__, None)


def test_generate_config_formats_annotations(
    module_factory: ModuleFactory,
) -> None:
    name = module_factory(
        """
        from __future__ import annotations

        from pathlib import Path
        from typing import Literal

        VALUE: int | None = None
        ITEMS: list[str] = []
        MAPPING: dict[str, int] = {}
        PATH: Path = Path("/tmp")
        CHOICE: Literal["a", "b"] = "a"
        UNTYPED = None
        FUNC = lambda: 1
        """,
    )
    source = generate_config(name, name="MyConfig")
    assert "class MyConfig(Config):" in source
    assert "from pathlib import Path" in source
    assert "from collections.abc import Callable" in source
    assert "FUNC: Callable[..., Any]" in source
    assert "UNTYPED: Any" in source

    module = _exec_source(source)
    try:
        typed_config = module.MyConfig
        hints = get_type_hints(typed_config)
        assert hints["VALUE"] == (int | None)
        assert hints["ITEMS"] == list[str]
        assert hints["MAPPING"] == dict[str, int]
        assert hints["PATH"] is Path
        assert hints["CHOICE"] == Literal["a", "b"]
        assert hints["UNTYPED"] is Any
    finally:
        sys.modules.pop(module.__name__, None)


def test_generated_config_warns_on_key_mismatch(
    module_factory: ModuleFactory,
) -> None:
    source_name = module_factory("A = 1\nB = 2\n")
    actual_name = module_factory("A = 1\n")
    source = generate_config(source_name)
    module = _exec_source(source)
    try:
        typed_config = module.TypedConfig
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert typed_config(source_name).A == 1

        with pytest.warns(
            UserWarning,
            match=r"missing=\['B'\], extra=\['EXTRA'\]",
        ):
            cfg = typed_config(actual_name, EXTRA=3)
        assert cfg.A == 1
        assert cfg.EXTRA == 3
    finally:
        sys.modules.pop(module.__name__, None)


def test_generate_config_errors() -> None:
    with pytest.raises(ValueError, match="No importable configuration module"):
        generate_config("example.unknown")

    with pytest.raises(ValueError, match="Invalid class name"):
        generate_config("example.tests", name="not valid")

    with pytest.raises(ValueError, match="Invalid class name"):
        generate_config("example.tests", name="class")


def test_generate_config_resolves_env_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MODCONFIG", "example.tests")
    source = generate_config("env:MODCONFIG")
    assert "example.tests" in source
