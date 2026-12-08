"""Standby months and run months, totalled separately, so that fixed cost paid
while the mill was idle is visible on its own. Pure functions on analyse() rows.

A month is 'standby' when recorded demand is at or below the off-season floor
share of contracted load (30% in the tariff config), otherwise 'run'.
A printed total is given only when every month in the group has that charge
entered; otherwise it is 'not available' and the months without it are named.
"""
import text
from engine import r2

LABELS = text.words("group_label")
TEXT = text.table("group")


def _printed_total(rows: list, key: str) -> tuple:
    missing = [r["month"] for r in rows if r[key] is None]
    if missing or not rows:
        return None, missing
    return r2(sum(r[key] for r in rows)), []


def _group(rows: list) -> dict:
    units = {}
    for r in rows:
        units[r["billing_unit"]] = units.get(r["billing_unit"], 0) + r["units_billed"]
    fixed, fixed_missing = _printed_total(rows, "fixed_chg")
    energy, energy_missing = _printed_total(rows, "energy_chg")
    return {
        "n": len(rows), "months": [r["month"] for r in rows], "units": units,
        "fixed_printed": fixed, "fixed_missing": fixed_missing,
        "energy_printed": energy, "energy_missing": energy_missing,
        # by our reading of the tariff, under normal billing
        "normal_demand": r2(sum(r["normal_demand"] for r in rows)),
        "normal_energy": r2(sum(r["normal_energy"] for r in rows)),
    }


def group_totals(rows: list) -> dict:
    rows = sorted(rows, key=lambda r: r["month"])
    loaded = {int(r["month"][5:7]) for r in rows}
    missing = [m for m in range(1, 13) if m not in loaded]
    return {
        "standby": _group([r for r in rows if r["type"] == "standby"]),
        "run": _group([r for r in rows if r["type"] == "run"]),
        "months_loaded": len(rows), "missing_months": missing, "partial": bool(missing),
    }


def explain_groups(g: dict, lang: str = "te") -> list:
    out = []
    for key in ("standby", "run"):
        x, t = g[key], TEXT[lang]
        v = dict(label=LABELS[lang][key], n=x["n"], months=", ".join(x["months"]))
        if x["n"] == 0:
            out.append(t["none"].format(**v))
        elif x["fixed_missing"]:
            out.append(t["fixed_na"].format(missing=", ".join(x["fixed_missing"]), **v))
        else:
            out.append(t["fixed"].format(fixed=x["fixed_printed"], **v))
    return out
