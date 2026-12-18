"""Shared DPS execution plan, errors and validation failures."""
from dataclasses import dataclass

from jsonschema import Draft201909Validator

ERRORS = dict(INVALID_ARGUMENT=400, UNAUTHENTICATED=401, FORBIDDEN=403, NOT_READY=409,
              CHECK_FAILED=422, OUTPUT_INVALID=500, SOURCE_UNAVAILABLE=503, TIMEOUT=504)


@dataclass(frozen=True)
class Rule:
    name: str
    query: str
    expected: int | float
    generated_date: bool = False


@dataclass(frozen=True)
class Plan:
    name: str
    version: str
    connection: str
    timeout: float
    day: str
    scope: str
    validator: Draft201909Validator
    role: str
    grants: str
    tables: frozenset[str]
    manifest: str
    ready: str
    checks: tuple[Rule, ...]
    statement: str
    column: str
    minimum: int
    row_rule: str
    product_id: str
    status: str
    description: dict
    lineage: dict
    schema: dict


class PackageError(ValueError):
    pass


def check(condition, location, reason="invalid or unsupported value"):
    if not condition:
        raise PackageError(f"{location}: {reason}")
