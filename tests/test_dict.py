"""Tests for update_from_dict."""

import logging
from pathlib import Path

import pytest

from modconfig import Config


def test_updates_only_existing_options_by_default() -> None:
    cfg = Config(VAR=1)
    cfg.update_from_dict({"VAR": 2, "NEW": 3})
    assert cfg.VAR == 2
    assert cfg.get("NEW") is None


def test_exist_only_false_adds_new_options() -> None:
    cfg = Config(VAR=1)
    cfg.update_from_dict({"VAR": 2, "NEW": 3}, exist_only=False)
    assert cfg.VAR == 2
    assert cfg.NEW == 3


def test_case_insensitive_and_skips_private_or_empty() -> None:
    cfg = Config(VAR=1)
    cfg.update_from_dict(
        {"var": 2, "_PRIVATE": 3, "": 4, "_": 5},
        exist_only=False,
    )
    assert cfg.VAR == 2
    assert list(cfg) == [("VAR", 2)]


def test_prefix_filters_and_strips() -> None:
    cfg = Config(VAR=1, VAR2=2)
    cfg.update_from_dict(
        {"CFG_VAR": 10, "CFG_VAR2": 20, "OTHER": 30, "cfg_var2": 21},
        exist_only=True,
        prefix="cfg_",
    )
    assert cfg.VAR == 10
    assert cfg.VAR2 == 21
    assert cfg.get("OTHER") is None


def test_prefix_that_leaves_empty_name_is_skipped() -> None:
    cfg = Config(VAR=1)
    cfg.update_from_dict(
        {"CFG_": 2, "CFG__PRIVATE": 3},
        exist_only=False,
        prefix="CFG_",
    )
    assert list(cfg) == [("VAR", 1)]


def test_processor_is_applied_before_conversion() -> None:
    cfg = Config(COUNT=1)
    cfg.update_from_dict({"COUNT": " 5 "}, processor=str.strip)
    assert cfg.COUNT == 5


def test_annotations_define_type_for_new_option() -> None:
    cfg = Config()
    cfg.update_from_dict(
        {"LIMIT": "10"},
        exist_only=False,
        annotations={"LIMIT": int},
    )
    assert cfg.LIMIT == 10


def test_stored_annotation_wins_over_passed_annotation() -> None:
    cfg = Config(LIMIT=1)
    cfg.update_from_dict({"LIMIT": "10"}, annotations={"LIMIT": str})
    assert cfg.LIMIT == 10


def test_unsupported_annotation_uses_identity() -> None:
    cfg = Config()
    cfg.update_from_dict(
        {"ITEM": "raw"},
        exist_only=False,
        annotations={"ITEM": Path},
    )
    assert cfg.ITEM == "raw"


def test_unsupported_value_type_uses_identity() -> None:
    cfg = Config()
    cfg.update_from_dict({"ITEM": None}, exist_only=False)
    assert cfg.ITEM is None
    cfg.update_from_dict({"ITEM": "text"})
    assert cfg.ITEM == "text"


def test_invalid_value_logs_warning_and_keeps_previous(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING, logger="modconfig")
    cfg = Config(COUNT=5)
    cfg.update_from_dict({"COUNT": "bad"})
    assert cfg.COUNT == 5
    assert "Ignored invalid configuration value given for COUNT: bad" in caplog.text
