"""Generate typed Config subclasses from config modules."""

from __future__ import annotations

import types
from inspect import getmembers, isfunction
from keyword import iskeyword
from pathlib import Path
from types import ModuleType
from typing import Any, Literal, Union, get_args, get_origin, get_type_hints

from .utils import filter_mod_value, resolve_module

_CONTAINER_TYPES: dict[type[Any], str] = {
    list: "list[Any]",
    dict: "dict[Any, Any]",
    tuple: "tuple[Any, ...]",
    set: "set[Any]",
    frozenset: "frozenset[Any]",
}


def _format_annotation(annotation: Any, imports: set[str]) -> str:  # noqa: C901, PLR0911, PLR0912
    """Render a type annotation as source code and collect its imports."""
    if annotation is Any:
        imports.add("from typing import Any")
        return "Any"
    if annotation is None or annotation is type(None):
        return "None"
    if annotation is Ellipsis:
        return "..."
    if isinstance(annotation, list):
        items = ", ".join(_format_annotation(item, imports) for item in annotation)
        return f"[{items}]"

    origin = get_origin(annotation)
    args = get_args(annotation)

    if origin is Union or origin is types.UnionType:
        return " | ".join(_format_annotation(arg, imports) for arg in args)

    if origin is Literal:
        imports.add("from typing import Literal")
        values = ", ".join(repr(arg) for arg in args)
        return f"Literal[{values}]"

    if origin is not None:
        origin_text = _format_annotation(origin, imports)
        if not args:
            return origin_text
        args_text = ", ".join(_format_annotation(arg, imports) for arg in args)
        return f"{origin_text}[{args_text}]"

    if isinstance(annotation, type):
        module = annotation.__module__
        if module == "builtins":
            return annotation.__qualname__
        if issubclass(annotation, Path):
            imports.add("from pathlib import Path")
            return "Path"
        if module == "typing":
            if annotation.__qualname__.startswith("_"):
                imports.add("from typing import Any")
                return "Any"
            imports.add(f"from typing import {annotation.__qualname__.split('.')[0]}")
            return annotation.__qualname__
        root = annotation.__qualname__.split(".")[0]
        imports.add(f"from {module} import {root}")
        return annotation.__qualname__

    imports.add("from typing import Any")
    return "Any"


def _infer_annotation(value: Any, imports: set[str]) -> str:
    """Infer a type annotation for an unannotated option value."""
    if value is None:
        imports.add("from typing import Any")
        return "Any"
    if isfunction(value):
        imports.add("from collections.abc import Callable")
        imports.add("from typing import Any")
        return "Callable[..., Any]"
    if isinstance(value, Path):
        imports.add("from pathlib import Path")
        return "Path"

    value_type = type(value)
    if value_type in _CONTAINER_TYPES:
        text = _CONTAINER_TYPES[value_type]
        if "Any" in text:
            imports.add("from typing import Any")
        return text

    return _format_annotation(value_type, imports)


def generate_config(
    *mods: str | ModuleType,
    name: str = "TypedConfig",
) -> str:
    """Generate source code for a typed Config subclass.

    Candidate modules are resolved like in ``Config`` and the first importable
    one is used for annotations and value types.

    :param mods: Module objects or import paths; the first importable is used.
    :param name: Name of the generated class.
    :return: Python source code.
    :raises ValueError: No module could be imported or the class name is invalid.
    """
    if not name.isidentifier() or iskeyword(name):
        raise ValueError(f"Invalid class name: {name}")

    mod = resolve_module(*mods)
    if mod is None:
        raise ValueError(f"No importable configuration module found in: {mods}")

    hints = get_type_hints(mod)
    fields: dict[str, str] = {}
    imports: set[str] = {
        "from typing import Any",
        "from warnings import warn",
    }
    for member_name, value in getmembers(mod, filter_mod_value):
        option_name = member_name.upper()
        if not option_name or option_name.startswith("_"):
            continue
        annotation = (
            _format_annotation(hints[member_name], imports)
            if member_name in hints
            else _infer_annotation(value, imports)
        )
        fields[option_name] = annotation

    lines = [
        f'"""Typed configuration generated from {mod.__name__}."""',
        "",
        "from __future__ import annotations",
        "",
    ]
    stdlib_imports = sorted(line for line in imports if not line.startswith("from modconfig"))
    if stdlib_imports:
        lines.extend(stdlib_imports)
        lines.append("")
    lines.extend(
        [
            "from modconfig import Config",
            "",
            "",
            f"class {name}(Config):",
            f'    """Typed configuration from ``{mod.__name__}``."""',
            "",
            "    __slots__ = ()",
        ],
    )
    if fields:
        lines.append("")
        lines.extend(f"    {field_name}: {fields[field_name]}" for field_name in sorted(fields))
    lines.extend(
        [
            "",
            "    def __init__(self, *mods: Any, **options: Any) -> None:",
            "        super().__init__(*mods, **options)",
            "        actual = {name for name, _ in self}",
            '        declared = set(getattr(type(self), "__annotations__", {}))',
            "        missing = sorted(declared - actual)",
            "        extra = sorted(actual - declared)",
            "        if missing or extra:",
            "            warn(",
            '                f"{type(self).__name__} options mismatch: "',
            '                f"missing={missing}, extra={extra}",',
            "                UserWarning,",
            "                stacklevel=2,",
            "            )",
        ],
    )
    return "\n".join(lines) + "\n"
