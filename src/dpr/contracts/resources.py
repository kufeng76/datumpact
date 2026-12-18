"""Locate fixed data relative to the imported module, never to the caller."""
from pathlib import Path

_PACKAGE = Path(__file__).resolve().parents[1]
_ROOT = _PACKAGE.parents[1]
SOURCE_CHECKOUT = _PACKAGE.parent.name == "src" and (_PACKAGE.parent / ".datumpact-source").is_file()
RESOURCES = _ROOT if SOURCE_CHECKOUT else _PACKAGE
