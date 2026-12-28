"""Hierarchic configuration for applications, kept in Python modules.

Options are loaded from one of several modules (development, production,
staging, ...) and may be overridden by keyword arguments and by OS
environment variables.
"""

from __future__ import annotations

# Runtime imports are intentional: get_type_hints() resolves annotations.
import logging
from importlib.metadata import PackageNotFoundError, version
from typing import Final

__version__: str
try:
    __version__ = version("modconfig")
except PackageNotFoundError:  # running from a source checkout
    __version__ = "0.0.0"

__license__: Final[str] = "MIT"

logger: Final[logging.Logger] = logging.getLogger("modconfig")

from .config import Config  # noqa: E402
from .generator import generate_config  # noqa: E402

__all__: Final[tuple[str, ...]] = ("Config", "generate_config", "logger")
