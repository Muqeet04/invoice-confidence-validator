"""Review routing, only for verified single-item, handling-only USD templates.
Preserve the vendor's scores. Never infer that a balanced invoice is correct.
"""

import json
import math
import re
from datetime import date
from decimal import Decimal


def route(values, extraction, grounding, *, simple_template=False, cutoff=0.80):
    if not simple_template:
        return "review: unsupported layout"
    try:
        for k in ("quantity", "unit_price", "line_amount", "handling", "total"):
            if (
                not 0.95 <= float(grounding[k]) <= 1
                or not 0 <= float(extraction[k]) <= 1
            ):
                return "review: uncertain source"
            pattern = (
                r"[1-9][0-9]{0,6}" if k == "quantity" else r"[0-9]{1,10}\.[0-9]{2}"
            )
            if not re.fullmatch(pattern, values[k]):
                return "review: format"
        if values["currency"] != "USD" or float(extraction["total"]) < 0.95:
            return "review: currency or total"
        q, u, a, h, t = (
            Decimal(values[k])
            for k in ("quantity", "unit_price", "line_amount", "handling", "total")
        )
        if q * u != a or a + h != t:
            return "review: arithmetic mismatch"
        return "corroborated" if float(extraction["handling"]) < cutoff else "standard"
    except (KeyError, TypeError, ValueError):
        return "review: missing or invalid data"


def date_review(value, score, received, *, max_days_ahead=0, cutoff=0.80):
    """Return independent reasons. Use None to permit future-dated invoices."""
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            return ["invalid date"]
    except (ValueError, TypeError):
        return ["invalid date"]
    reasons = []
    if max_days_ahead is not None and (parsed - received).days > max_days_ahead:
        reasons.append("after permitted invoice window")
    try:
        if not cutoff <= float(score) <= 1:
            reasons.append("check extraction score")
    except (ValueError, TypeError):
        reasons.append("missing score")
    return reasons


def inspect_result(
    fields, received, *, simple_template=False, max_days_ahead=0, cutoff=0.80
):
    """Pass the field dictionary with nested value and score from Extract JSON."""
    values = {k: v.get("value") for k, v in fields.items() if isinstance(v, dict)}
    scores = {
        k: (v.get("score") or {}) for k, v in fields.items() if isinstance(v, dict)
    }
    ex = {k: v.get("extraction_score") for k, v in scores.items()}
    gr = {k: v.get("grounding_score") for k, v in scores.items()}
    return dict(
        date_review=date_review(
            values.get("date"),
            ex.get("date"),
            received,
            max_days_ahead=max_days_ahead,
            cutoff=cutoff,
        ),
        handling_route=route(
            values, ex, gr, simple_template=simple_template, cutoff=cutoff
        ),
    )


FIELDS = (
    "invoice_id",
    "date",
    "currency",
    "quantity",
    "unit_price",
    "line_amount",
    "handling",
    "total",
)


def unique(pairs):
    result = {}
    for key, v in pairs:
        if key in result:
            raise ValueError("Duplicate key in JSON.")
        result[key] = v
    return result


def parse_fields(raw):
    if len(raw) > 1048576:
        raise ValueError("Limit input to 1 MiB.")
    try:
        obj = json.loads(raw, object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise ValueError("Use valid JSON with unique keys.") from exc
    if not isinstance(obj, dict) or not any(k in obj for k in FIELDS):
        raise ValueError("Provide the field dictionary as shown in the example.")
    for key in FIELDS:
        if key not in obj:
            continue
        field = obj[key]
        if (
            not isinstance(field, dict)
            or not isinstance(field.get("value"), str)
            or len(field["value"]) > 200
        ):
            raise ValueError(f"{key} needs a string value up to 200 characters.")
        score = field.get("score", {})
        if not isinstance(score, dict):
            raise ValueError(f"Invalid score object for {key}.")
        for name in ("extraction_score", "grounding_score"):
            if name not in score:
                continue
            x = score[name]
            if type(x) not in (int, float) or not 0 <= x <= 1 or not math.isfinite(x):
                raise ValueError(f"{key} needs numeric scores between 0 and 1.")
    return {k: obj[k] for k in FIELDS if k in obj}


def assess(fields, received, cutoff=0.80, days=0, simple=False):
    flags = {}
    for k in FIELDS:
        obj = fields.get(k, {})
        score = obj.get("score", {})
        ex = score.get("extraction_score")
        gr = score.get("grounding_score")
        reasons = []
        if not obj.get("value", "").strip():
            reasons.append("Missing value")
        if gr is None or gr < 0.95:
            reasons.append("Check grounding")
        if ex is None or ex < cutoff:
            reasons.append("Check extraction")
        flags[k] = reasons
    result = inspect_result(
        fields, received, max_days_ahead=days, simple_template=simple, cutoff=cutoff
    )
    for reason in result["date_review"]:
        if reason not in ("check extraction score", "missing score"):
            flags["date"].append(reason.capitalize())
    status = result["handling_route"]
    if status == "corroborated":
        flags["handling"] = (
            ["Check arithmetic support"]
            if any(flags[k] for k in ("total", "currency"))
            else []
        )
    if status.startswith("review:"):
        flags["handling"].append(status.split(": ")[1].capitalize())
    return flags, status
