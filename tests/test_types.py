"""Tests for option type conversion."""

from __future__ import annotations

from typing import TYPE_CHECKING, get_type_hints

from modconfig import Config

if TYPE_CHECKING:
    from .conftest import ModuleFactory


def test_types_are_inferred_from_first_value() -> None:
    cfg = Config(
        PORT=80,
        RATIO=1.5,
        FLAG=True,
        NAME="initial",
        ITEMS=[],
        MAPPING={},
    )
    cfg.update(
        PORT="8080",
        RATIO="2.5",
        FLAG=0,
        NAME=123,
        ITEMS=(1, 2),
        MAPPING=[("a", 1)],
    )
    assert cfg.PORT == 8080
    assert cfg.RATIO == 2.5
    assert cfg.FLAG is False
    assert cfg.NAME == "123"
    assert cfg.ITEMS == [1, 2]
    assert cfg.MAPPING == {"a": 1}


def test_annotation_wins_when_initial_value_is_none(
    module_factory: ModuleFactory,
) -> None:
    name = module_factory(
        """
        TEXT: str = None
        """,
    )
    cfg = Config(name)
    assert cfg.TEXT is None
    cfg.update(TEXT=123)
    assert cfg.TEXT == "123"


def test_module_annotation_converts_existing_value() -> None:
    cfg = Config("example.tests")
    assert cfg.LIMIT is None
    cfg.update_from_dict({"limit": "0.22"})
    assert cfg.LIMIT == 0.22


def test_invalid_conversion_does_not_overwrite_value() -> None:
    cfg = Config(PORT=80)
    cfg.update(PORT="not-a-port")
    assert cfg.PORT == 80


def test_type_hints_are_resolvable() -> None:
    for method in (
        Config.__init__,
        Config.__iter__,
        Config.update_from_dict,
        Config.update_from_module,
        Config.update_from_env,
        Config.update_from_envfile,
    ):
        assert get_type_hints(method)
