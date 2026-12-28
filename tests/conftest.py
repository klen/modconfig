"""Shared test fixtures."""

from __future__ import annotations

import sys
import textwrap
from importlib import invalidate_caches
from typing import TYPE_CHECKING, Protocol

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path


class ModuleFactory(Protocol):
    """Write a temporary config module and return its import path."""

    def __call__(self, source: str, name: str | None = None) -> str:
        """Create a temporary module and return its import name."""
        ...


@pytest.fixture
def module_factory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[ModuleFactory]:
    """Create importable temporary config modules."""
    counter = 0
    created: list[str] = []
    monkeypatch.syspath_prepend(str(tmp_path))

    def make(source: str, name: str | None = None) -> str:
        nonlocal counter
        counter += 1
        modname = name or f"_modconfig_test_module_{counter}"
        path = tmp_path / f"{modname}.py"
        path.write_text(textwrap.dedent(source))
        invalidate_caches()
        sys.modules.pop(modname, None)
        created.append(modname)
        return modname

    yield make

    for modname in created:
        sys.modules.pop(modname, None)
