import os
import re
from importlib import import_module
from inspect import isbuiltin, isclass, ismodule
from json import loads
from pathlib import Path
from types import ModuleType
from typing import Any

from . import logger

_ENV_LINE_RE = re.compile(
    r"^\s*(?:export\s+)?(?P<name>[A-Za-z_]\w*)\s*=\s*(?P<value>.*?)\s*$",
)
_ENV_QUOTED_RE = re.compile(r"""^(?P<quote>["'])(?P<value>.*)(?P=quote)$""")
_ENV_COMMENT_RE = re.compile(r"\s+#.*$")


def filter_mod_value(value: Any) -> bool:
    if isbuiltin(value) or isclass(value) or ismodule(value):
        return False
    return getattr(type(value), "__module__", None) not in {"__future__", "typing"}


def resolve_module(*mods: str | ModuleType) -> ModuleType | None:
    """Return the first importable module from the given candidates."""
    for mod in mods:
        try:
            if isinstance(mod, str):
                if mod.lower().startswith("env:"):
                    mod = os.environ[mod[4:]]
                mod = import_module(mod)
        except (ImportError, KeyError, ValueError):
            logger.debug("Ignore invalid configuration module given: %s", mod)
        else:
            return mod
    return None


def process_env_value(value: str) -> object:
    try:
        return loads(value)
    except ValueError:
        return value


def read_envfile(path: str | os.PathLike[str]) -> dict[str, str]:
    """Read ``KEY=VALUE`` pairs from an env file."""
    options: dict[str, str] = {}
    try:
        with Path(path).open(encoding="utf-8") as file:
            for line in file:
                match = _ENV_LINE_RE.match(line)
                if not match:
                    continue

                value = match["value"]
                quoted = _ENV_QUOTED_RE.match(value)
                value = quoted["value"] if quoted else _ENV_COMMENT_RE.sub("", value)
                options[match["name"]] = value
    except OSError:
        logger.warning("Ignore invalid environment file given: %s", path)
    return options


def identity(value: Any) -> Any:
    """Return the given value unchanged."""
    return value
