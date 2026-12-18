"""Compatibility imports for dpr.contracts.loader."""
from .contracts.loader import (
    SCHEMAS, BIND, read, StrictLoader, standard,
    document, fixed, shape, identifier, request, binding, contracts, rules, output,
    compile_draft, compile_package,
)
from .contracts.model import ERRORS, Rule, Plan, PackageError, check
