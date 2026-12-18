"""Identity and date checks run before acquiring a connection."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from dpr.contracts import Plan


def business_today(now: datetime | None = None) -> date:
    shanghai = ZoneInfo("Asia/Shanghai")
    return (now.astimezone(shanghai) if now else datetime.now(shanghai)).date()


def authenticated(principal):
    return (type(principal) is dict and type(principal.get("id")) is str
            and bool(principal["id"].strip()))


def visible(plan, principal):
    if not authenticated(principal):
        return False
    roles, grants = principal.get("roles"), principal.get(plan.grants)
    return (all(type(items) is list and items and
                all(type(item) is str and item.strip() for item in items)
                for items in (roles, grants)) and plan.role in roles)


def authorize(plan: Plan, params, principal, today: date) -> str | None:
    if not authenticated(principal):
        return "UNAUTHENTICATED"
    if (type(params) is not dict or
            any(type(k) is not str or type(v) is not str or not v.isprintable()
                for k, v in params.items()) or not plan.validator.is_valid(params)):
        return "INVALID_ARGUMENT"
    try:
        day = date.fromisoformat(params[plan.day])
    except ValueError:
        return "INVALID_ARGUMENT"
    if day >= today or day.isoformat() != params[plan.day]:
        return "INVALID_ARGUMENT"
    if not visible(plan, principal) or params[plan.scope] not in principal[plan.grants]:
        return "FORBIDDEN"
    return None
