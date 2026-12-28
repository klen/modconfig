from __future__ import annotations

# Runtime imports are intentional: get_type_hints() resolves annotations.
import os
from collections.abc import Callable, Iterator, Mapping  # noqa: TC003
from inspect import getmembers
from types import ModuleType  # noqa: TC003
from typing import Any, Final, cast, get_type_hints
from warnings import warn

from . import logger
from .utils import (
    filter_mod_value,
    identity,
    process_env_value,
    read_envfile,
    resolve_module,
)

types_supported: Final[frozenset[type]] = frozenset(
    {int, float, bool, str, bytes, object, list, tuple, dict},
)


class Config:
    """Application configuration loaded from Python modules and overrides.

    Options are stored under upper-cased names, so access is case-insensitive:
    ``cfg.database``, ``cfg.DATABASE`` and ``cfg["database"]`` are the same
    option. The type of an option comes from the first value it receives;
    later values are converted to that type, and a value that cannot be
    converted is logged and ignored.

    Modules given on init are loaded first, then keyword options are applied.
    Call ``update_from_env()`` to override options from the OS environment.
    """

    __slots__ = "__converters", "__storage"

    def __init__(
        self,
        *mods: str | ModuleType,
        **options: Any,
    ) -> None:
        """Initialize the config.

        :param mods: Module objects or import paths. The first one that can be
            imported is used, the rest are fallbacks; a path prefixed with
            ``env:`` is looked up in the OS environment first.
        :param options: Option overrides applied after the modules are loaded.
        """
        self.__storage: dict[str, object] = {}
        self.__converters: dict[str, Callable[[Any], Any]] = {}

        self.update_from_module(*mods)
        self.update(**options)

    def __str__(self) -> str:
        """Show the loaded options."""
        return f"{{{' '.join(k for k in self.__storage)}}}"

    def __repr__(self) -> str:
        """Show the loaded options."""
        return f"<Config {self}>"

    def __iter__(self) -> Iterator[tuple[str, object]]:
        """Iterate over ``(NAME, value)`` pairs."""
        return iter(self.__storage.items())

    def __len__(self) -> int:
        """Return the number of options."""
        return len(self.__storage)

    def __getattr__(self, name: str) -> Any:
        """Look an option up as an attribute.

        :raises AttributeError: The option is not set.
        """
        try:
            return self.__storage[name.upper()]
        except KeyError:
            raise AttributeError(f"Invalid option: {name}") from None

    def __getitem__(self, name: str) -> Any:
        """Look an option up by name.

        :raises KeyError: The option is not set.
        """
        return self.__storage[name.upper()]

    def get(self, name: str, default: object = None) -> Any:
        """Look an option up by name, falling back to ``default``.

        :param name: Option name, case-insensitive.
        :param default: Returned when the option is not set.
        """
        return self.__storage.get(name.upper(), default)

    def update(self, **options: Any) -> None:
        """Apply option overrides on top of the current options."""
        self.update_from_dict(options, exist_only=False)

    def update_from_dict(
        self,
        options: Mapping[str, object],
        *,
        exist_only: bool = True,
        prefix: str | None = None,
        processor: Callable[[Any], Any] = identity,
        annotations: Mapping[str, Any] | None = None,
    ) -> None:
        """Merge options from a mapping into the configuration.

        Option names are upper-cased and options starting with ``_`` are
        skipped.

        :param options: Raw ``name -> value`` pairs.
        :param exist_only: Only update options that are already set, which
            keeps unknown names out of the config (used for the environment).
        :param prefix: Only accept names starting with the prefix, and strip it
            before storing.
        :param processor: Called on each raw value before type conversion, e.g.
            to parse JSON.
        :param annotations: Option types by original name, usually module type
            hints; they win over the type of the value.
        """
        annotations = annotations or {}
        prefix_length = 0
        if prefix:
            prefix = prefix.upper()
            prefix_length = len(prefix)

        for name, value in options.items():
            annotation = annotations.get(name)
            name = name.upper()

            if prefix:
                if not name.startswith(prefix):
                    continue

                name = name[prefix_length:]

            if not name or name.startswith("_"):
                continue

            if exist_only and name not in self.__storage:
                continue

            if name in self.__storage:
                converter = self.__converters[name]

            else:
                if not annotation:
                    annotation = type(value)

                converter = (
                    cast("Callable[[Any], Any]", annotation)
                    if annotation in types_supported
                    else identity
                )
                self.__converters[name] = converter

            try:
                value = processor(value)
                if value is not None:
                    value = converter(value)

                self.__storage[name] = value
            except (ValueError, TypeError):
                logger.warning(
                    "Ignored invalid configuration value given for %s: %s",
                    name,
                    value,
                )
                continue

    def update_from_module(
        self,
        *mods: str | ModuleType,
        exist_only: bool = False,
    ) -> str | None:
        """Load options from the first available module.

        Candidates are tried in order, skipping missing or invalid modules;
        only the first importable one is loaded, the rest are never merged.

        :param mods: Module objects or import paths. A path prefixed with
            ``env:`` is looked up in the OS environment first.
        :param exist_only: Only update options that are already set.
        :return: Name of the loaded module, or None when nothing was imported.
        """
        mod = resolve_module(*mods)
        if mod is None:
            return None

        members = getmembers(mod, filter_mod_value)
        self.update_from_dict(
            dict(members),
            exist_only=exist_only,
            annotations=get_type_hints(mod),
        )
        return mod.__name__

    def update_from_modules(
        self,
        *mods: str | ModuleType,
        exist_only: bool = False,
    ) -> str | None:
        """Call :meth:`update_from_module` instead of this deprecated alias."""
        warn(
            "update_from_modules() is deprecated; use update_from_module() instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.update_from_module(*mods, exist_only=exist_only)

    def update_from_env(self, prefix: str | None = None) -> None:
        """Update the configuration from environment variables.

        Only options that are already set are updated. Values are parsed as
        JSON when possible and stay strings otherwise.

        :param prefix: Variable name prefix; only matching variables are read,
            and the prefix is stripped from the option names.
        """
        self.update_from_dict(
            os.environ,
            exist_only=True,
            prefix=prefix,
            processor=process_env_value,
        )

    def update_from_envfile(
        self,
        *paths: str | os.PathLike[str],
        prefix: str | None = None,
    ) -> None:
        """Update the configuration from env files.

        Files are applied in order, so later files override earlier values.
        Missing or unreadable files are skipped. Only options that are already
        set are updated; values are parsed as JSON when possible.

        :param paths: Paths to ``.env`` files.
        :param prefix: Variable name prefix; only matching names are read, and
            the prefix is stripped from the option names.
        """
        for path in paths:
            self.update_from_dict(
                read_envfile(path),
                exist_only=True,
                prefix=prefix,
                processor=process_env_value,
            )
