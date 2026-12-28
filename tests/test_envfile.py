"""Tests for environment file loading."""

from __future__ import annotations

from typing import TYPE_CHECKING

from modconfig import Config

if TYPE_CHECKING:
    from pathlib import Path


def _write_envfile(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def test_update_from_envfile_parses_values(tmp_path: Path) -> None:
    envfile = _write_envfile(
        tmp_path / ".env",
        """
        # comment
        MC_STR=plain
        MC_INT=42
        MC_FLOAT=2.5
        MC_BOOL=false
        MC_LIST=[1, 2]
        MC_DICT={"a": 1}
        MC_EMPTY=
        MC_QUOTED="hello world"
        export MC_EXPORTED=exported
        MC_INLINE=value # comment
        MC_EQUALS=a=b
        INVALID LINE
        _PRIVATE=ignored
        MC_UNKNOWN=unknown
        """,
    )
    cfg = Config(
        MC_STR="old",
        MC_INT=0,
        MC_FLOAT=1.0,
        MC_BOOL=True,
        MC_LIST=[],
        MC_DICT={},
        MC_EMPTY="old",
        MC_QUOTED="old",
        MC_EXPORTED="old",
        MC_INLINE="old",
        MC_EQUALS="old",
    )
    cfg.update_from_envfile(envfile)
    assert cfg.MC_STR == "plain"
    assert cfg.MC_INT == 42
    assert cfg.MC_FLOAT == 2.5
    assert cfg.MC_BOOL is False
    assert cfg.MC_LIST == [1, 2]
    assert cfg.MC_DICT == {"a": 1}
    assert cfg.MC_EMPTY == ""
    assert cfg.MC_QUOTED == "hello world"
    assert cfg.MC_EXPORTED == "exported"
    assert cfg.MC_INLINE == "value"
    assert cfg.MC_EQUALS == "a=b"
    assert cfg.get("INVALID LINE") is None
    assert cfg.get("PRIVATE") is None
    assert cfg.get("MC_UNKNOWN") is None


def test_update_from_envfile_multiple_paths(tmp_path: Path) -> None:
    first = _write_envfile(
        tmp_path / "first.env",
        "VALUE=first\nKEEP=one\n",
    )
    second = _write_envfile(
        tmp_path / "second.env",
        "VALUE=second\n",
    )
    missing = tmp_path / "missing.env"
    cfg = Config(VALUE="old", KEEP="old")
    cfg.update_from_envfile(first, missing, second)
    assert cfg.VALUE == "second"
    assert cfg.KEEP == "one"


def test_update_from_envfile_prefix(tmp_path: Path) -> None:
    envfile = _write_envfile(
        tmp_path / ".env",
        "APP_VALUE=from-file\nOTHER=ignored\n",
    )
    cfg = Config(VALUE="old", OTHER="old")
    cfg.update_from_envfile(envfile, prefix="app_")
    assert cfg.VALUE == "from-file"
    assert cfg.OTHER == "old"


def test_update_from_envfile_no_paths() -> None:
    cfg = Config(VALUE="old")
    cfg.update_from_envfile()
    assert cfg.VALUE == "old"


def test_update_from_envfile_skips_missing_file(tmp_path: Path) -> None:
    cfg = Config(VALUE="old")
    cfg.update_from_envfile(tmp_path / "missing.env")
    assert cfg.VALUE == "old"
