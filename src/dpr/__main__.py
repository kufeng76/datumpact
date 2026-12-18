"""Compatibility imports for dpr.cli.main."""
from .cli.main import arguments, params, run, main


if __name__ == "__main__":
    raise SystemExit(main())
