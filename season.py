"""Seasonal declaration: the arithmetic for a season the owner chooses.

By the team's reading of the order, a season is a block of continuous months
declared in advance; the chosen season months are billed under normal rules and
every other month under off-season rules. This module never picks or ranks a
season. It only works out the totals for the one it is given.
"""
from dataclasses import replace

import text

from engine import (r2, SEASON_RULES, BillError, billing_demand, fmt_qty, month_type, short_run,
                    structure_cost, tv)

MONTH_NAMES = {lang: [text.w(f"month.{i}", lang) for i in range(1, 13)] for lang in text.LANGS}


def min_season_months() -> int:
    return int(SEASON_RULES["min_months"]["value"])


def season_months(start: int, length: int) -> list:
    """Calendar month numbers (1-12) of a continuous season; may wrap past December."""
    lo = min_season_months()
    if not isinstance(start, int) or isinstance(start, bool) or not 1 <= start <= 12:
        raise BillError("season_start")
    if not isinstance(length, int) or isinstance(length, bool):
        raise BillError("season_whole")
    if length < lo:
        raise BillError("season_short", lo=lo, length=length)
    if length > 12:
        raise BillError("season_long")
    return [(start - 1 + i) % 12 + 1 for i in range(length)]


def month_number(b) -> int:
    return int(b.month[5:7])


def _off_minus_normal(b, units: float) -> float:
    bb = replace(b, units=units)
    return structure_cost(bb, True)["total"] - structure_cost(bb, False)["total"]


def break_even_units(b):
    """Units at which this month costs the same under both billings, with its recorded
    demand unchanged. Above it, off-season billing is higher. Found from the tariff
    config alone (the cost lines are straight between the minimum-energy points)."""
    m = tv(b.conn, "min_units_per_kva") or 0.0
    pts = sorted({0.0, m * billing_demand(b, False), m * billing_demand(b, True)})
    pts.append(pts[-1] + 1000.0)
    gap = [_off_minus_normal(b, u) for u in pts]
    if gap[0] >= 0:
        return 0.0
    for i in range(1, len(pts)):
        if gap[i] >= 0:
            return r2(pts[i - 1] + (pts[i] - pts[i - 1]) * -gap[i - 1] / (gap[i] - gap[i - 1]))
    slope = (gap[-1] - gap[-2]) / (pts[-1] - pts[-2])
    if slope <= 0:
        return None
    return r2(pts[-1] - gap[-1] / slope)


def season_plan(bills: list, start: int, length: int, lf_limit: float = None) -> dict:
    season = season_months(start, length)
    seen = {}
    for b in bills:
        n = month_number(b)
        if n in seen:
            raise BillError("same_month", a=seen[n], b=b.month)
        seen[n] = b.month
    rows = []
    for b in sorted(bills, key=lambda x: x.month):
        n, o = structure_cost(b, False)["total"], structure_cost(b, True)["total"]
        in_season = month_number(b) in season
        limit = r2(tv(b.conn, "floor_off") * b.contracted)
        be = break_even_units(b)
        higher = (not in_season) and o > n
        reasons = []
        if higher:
            if b.recorded > limit:
                reasons.append("demand")
            if be is not None and b.units > be:
                reasons.append("units")
        # Extra fixed/demand charge a short run causes under off-season billing:
        # the charge on recorded demand minus the charge on the off-season floor.
        # Only for off-season months of the plan: under normal LT billing the fixed
        # charge is on contracted load either way.
        is_short = short_run(b, lf_limit)
        on_recorded = on_floor = extra = None
        if is_short and not in_season:
            on_recorded = structure_cost(b, True)["demand"]
            on_floor = r2(limit * tv(b.conn, "demand_rate_off"))
            extra = r2(on_recorded - on_floor)
        rows.append({
            "month": b.month, "month_no": month_number(b), "in_season": in_season,
            "type": month_type(b), "short_run": is_short,
            "on_recorded": on_recorded, "on_floor": on_floor, "extra_fixed": extra,
            "declared_off": b.declared_off, "units": b.units, "billing_unit": b.billing_unit,
            "recorded": b.recorded, "limit": limit,
            "floor_pct": tv(b.conn, "floor_off") * 100, "break_even": be,
            "normal": n, "off": o, "chosen": n if in_season else o,
            "off_higher": higher, "higher_by": r2(o - n) if higher else None,
            "reasons": reasons,
        })
    total_none = r2(sum(r["normal"] for r in rows))
    total_declared = r2(sum(r["chosen"] for r in rows))
    missing = [m for m in range(1, 13) if m not in seen]
    marked_off = [r["month"] for r in rows if r["declared_off"]]
    short_off = [r for r in rows if r["extra_fixed"] is not None]
    return {
        "start": start, "length": length, "season": season, "rows": rows,
        "months_loaded": len(rows), "missing": missing, "partial": bool(missing),
        "total_none": total_none, "total_declared": total_declared,
        "diff": r2(total_none - total_declared),   # > 0: declared season is lower
        "already_seasonal": bool(marked_off), "marked_off": marked_off,
        "short_run_off_months": [r["month"] for r in short_off],
        "extra_fixed_total": r2(sum(r["extra_fixed"] for r in short_off)),
        "season_marked_off": [r["month"] for r in rows if r["in_season"] and r["declared_off"]],
    }


# ---------------------------------------------------------------------------
# Text: templates filled with computed values. Numbers appear in the same order
# in both languages.
# ---------------------------------------------------------------------------
TEXT = text.table("season")
LIMITS = text.numbered("season.limit")


def season_label(plan: dict, lang: str) -> str:
    names = MONTH_NAMES[lang]
    return TEXT[lang]["season"].format(a=names[plan["season"][0] - 1],
                                       b=names[plan["season"][-1] - 1], length=plan["length"])


def higher_lines(row: dict, lang: str) -> str:
    """The mark for one off-season month that comes out higher, with its reasons."""
    t = TEXT[lang]
    v = dict(row, recorded_s=fmt_qty(row["recorded"]), limit_s=fmt_qty(row["limit"]),
             pct_s=fmt_qty(row["floor_pct"]), units_s=fmt_qty(row["units"]),
             be_s=fmt_qty(row["break_even"]))
    parts = [t["higher"].format(**v)]
    parts += [t["r_" + code].format(**v) for code in row["reasons"]]
    return " ".join(parts)


def short_run_lines(plan: dict, lang: str) -> list:
    """Facts only: the extra fixed charge each short run causes under off-season
    billing, and their total when there are two or more. No advice."""
    t, out = TEXT[lang], []
    for r in plan["rows"]:
        if r["extra_fixed"] is not None:
            out.append(t["short_extra"].format(
                **dict(r, recorded_s=fmt_qty(r["recorded"]), limit_s=fmt_qty(r["limit"]),
                       pct_s=fmt_qty(r["floor_pct"]))))
    months = plan["short_run_off_months"]
    if len(months) >= 2:
        out.append(t["short_total"].format(k=len(months), months=", ".join(months),
                                           total=plan["extra_fixed_total"]))
    return out


def explain_plan(plan: dict, lang: str = "te") -> list:
    t, names = TEXT[lang], MONTH_NAMES[lang]
    v = dict(n=plan["months_loaded"], none=plan["total_none"], decl=plan["total_declared"],
             absdiff=abs(plan["diff"]), season=season_label(plan, lang))
    out = []
    if plan["partial"]:
        out.append(t["partial"].format(n=plan["months_loaded"],
                                       missing=", ".join(names[m - 1] for m in plan["missing"])))
    rev = plan["already_seasonal"]
    if rev:
        out.append(t["already"].format(months=", ".join(plan["marked_off"])))
    out.append(t["totals_rev" if rev else "totals_fwd"].format(**v))
    # the direction word describes the option named second in the sentence above
    second_minus_first = plan["diff"] if rev else -plan["diff"]
    key = ("diff_lower" if second_minus_first < 0 else
           "diff_higher" if second_minus_first > 0 else "diff_same")
    out.append(t[key].format(**v))
    out += [higher_lines(r, lang) for r in plan["rows"] if r["off_higher"]]
    out += short_run_lines(plan, lang)
    if plan["season_marked_off"]:
        out.append(t["conflict"].format(months=", ".join(plan["season_marked_off"])))
    return out


def limits(lang: str = "te") -> list:
    return list(LIMITS[lang])
