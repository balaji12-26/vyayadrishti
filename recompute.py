"""Step 6: recompute each bill's fixed/demand and energy charges from the tariff
config and set them beside the printed charges.

Each bill is recomputed under the mode it was actually billed in: off-season
rules if the bill is marked declared off-season, normal rules otherwise.
A difference is reported as "does not match our reading of the tariff". It is
never called a billing error: our reading leaves several things out.
"""
import text
from engine import (r2, FIELD_NAMES, TARIFF_YEAR, TOLERANCE, fmt_qty, structure_cost,
                    tariff_table, tv)

TOD_FIELDS = ["tod_peak", "tod_offpeak", "tod_normal"]


def in_tariff_year(month: str) -> bool:
    return TARIFF_YEAR["first_month"] <= month <= TARIFF_YEAR["last_month"]


def _compare(printed, calc: float, field: str) -> dict:
    if printed is None:
        return {"available": False, "missing": [field]}
    # difference = printed charge as shown - our figure as shown
    diff = r2(r2(printed) - r2(calc))
    return {"available": True, "missing": [], "printed": printed, "calc": calc,
            "diff": diff, "ok": abs(diff) <= TOLERANCE}


def check_tod(b):
    """Peak + off-peak + normal-hours units vs billed units, as a fact.
    None when no time-of-day field is filled; not available when only some are."""
    filled = [k for k in TOD_FIELDS if getattr(b, k) is not None]
    if not filled:
        return None
    if len(filled) < len(TOD_FIELDS):
        return {"available": False, "missing": [k for k in TOD_FIELDS if k not in filled]}
    total = sum(getattr(b, k) for k in TOD_FIELDS)
    return {"available": True, "missing": [], "sum": total, "billed": b.units,
            "ok": abs(total - b.units) <= TOLERANCE}


def recompute(b) -> dict:
    off = bool(b.declared_off)
    c = structure_cost(b, off)
    sfx = "_off" if off else ""
    rate = tv(b.conn, "demand_rate" + sfx)
    mult = tv(b.conn, "excess_multiplier")
    excess = (b.recorded - b.contracted) if (mult is not None and b.recorded > b.contracted) else 0
    table = tariff_table()
    return {
        "month": b.month, "mode": "off" if off else "normal", "billing_unit": b.billing_unit,
        # fixed / demand charge: billing demand x rate (+ demand above contracted x extra rate)
        "billing_demand": c["billing_demand"], "demand_rate": rate,
        "excess_demand": excess, "excess_rate": rate * (mult - 1) if excess else None,
        "fixed_calc": c["demand"],
        # energy charge: units x rate (units raised to the minimum where the tariff has one)
        "units": b.units, "energy_units": c["energy_units"],
        "min_energy_applied": c["energy_units"] > b.units,
        "energy_rate": tv(b.conn, "energy" + sfx), "energy_calc": c["energy"],
        "fixed": _compare(b.fixed_chg, c["demand"], "fixed_chg"),
        "energy": _compare(b.energy_chg, c["energy"], "energy_chg"),
        "outside_tariff_year": not in_tariff_year(b.month),
        "tod": {k: getattr(b, k) for k in TOD_FIELDS if getattr(b, k) is not None},
        "tod_check": check_tod(b),
        "max_kw": tv("LT", "max_contracted"),
        "unverified": sum(not r["verified"] for r in table), "tariff_values": len(table),
    }


def any_mismatch(rc: dict) -> bool:
    return any(rc[k]["available"] and not rc[k]["ok"] for k in ("fixed", "energy"))


TEXT = text.table("recompute")
for _lang in text.LANGS:
    TEXT[_lang]["mode"] = text.words("mode")[_lang]
    TEXT[_lang]["tod"] = text.words("tod")[_lang]


def working(rc: dict, which: str, lang: str = "en") -> str:
    """The arithmetic for one charge: billing demand x rate, or units x rate."""
    t = TEXT[lang]
    v = dict(rc, mode=t["mode"][rc["mode"]], bd_s=fmt_qty(rc["billing_demand"]),
             ex_s=fmt_qty(rc["excess_demand"]), eu_s=fmt_qty(rc["energy_units"]),
             units_s=fmt_qty(rc["units"]))
    if which == "fixed":
        return t["fixed_excess" if rc["excess_demand"] else "fixed"].format(**v)
    return t["energy_min" if rc["min_energy_applied"] else "energy"].format(**v)


def _comparison(rc: dict, which: str, lang: str) -> str:
    t, c = TEXT[lang], rc[which]
    if not c["available"]:
        return t["na"].format(fields=", ".join(FIELD_NAMES[lang][f] for f in c["missing"]))
    return t["match" if c["ok"] else "mismatch"].format(**c)


def explain_recompute(rc: dict, lang: str = "te") -> list:
    """Order: tariff-year label, fixed, energy, time-of-day note and sum check, what our reading
    leaves out (only when something does not match)."""
    t, out = TEXT[lang], []
    if rc["outside_tariff_year"]:
        out.append(t["outside"].format(month=rc["month"], fy=TARIFF_YEAR["label"]))
    for which in ("fixed", "energy"):
        out.append(working(rc, which, lang) + " " + _comparison(rc, which, lang))
    if rc["tod"]:
        parts = ", ".join(f"{t['tod'][k]} {fmt_qty(v)} {rc['billing_unit']}"
                          for k, v in rc["tod"].items())
        out.append(t["tod_note"].format(parts=parts))
        c = rc["tod_check"]
        if not c["available"]:
            out.append(t["tod_na"].format(
                fields=", ".join(FIELD_NAMES[lang][f] for f in c["missing"])))
        else:
            out.append(t["tod_ok" if c["ok"] else "tod_bad"].format(
                p_s=fmt_qty(rc["tod"]["tod_peak"]), o_s=fmt_qty(rc["tod"]["tod_offpeak"]),
                n_s=fmt_qty(rc["tod"]["tod_normal"]), sum_s=fmt_qty(c["sum"]),
                billed_s=fmt_qty(c["billed"]), billing_unit=rc["billing_unit"]))
    if any_mismatch(rc):
        out.append(t["left_out"].format(max_s=fmt_qty(rc["max_kw"]), **rc))
    return out
