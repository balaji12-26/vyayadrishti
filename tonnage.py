"""Step 7: optional tonnage. Electricity cost and units per quintal of paddy
milled, from the printed bill. Pure functions on analyse() rows.

- Tonnage is paddy milled in the bill period, entered by the owner, per bill.
- Fixed cost per quintal    = printed fixed charge / quintals.
- Variable cost per quintal = (printed energy + duty + other levies) / quintals.
- Units per quintal         = units billed / quintals.
- No tonnage means no per-quintal figure: never a division by zero, never a
  guessed tonnage. A standby month with no tonnage shows its cost as standby cost.
- No milling rate is built in. The owner may type the charge they are paid.
- Only units per quintal is checked for unusual months. The rupee figures are
  not: fixed cost per quintal rises whenever less paddy is milled.
- A figure derived from figures shown on screen is worked out from those
  two-decimal figures, so a hand check gives the same answer.
- Tonnage is session-only: see entry.SESSION_ONLY_FIELDS and for_summary().
"""
import text
from engine import r2, FIELD_NAMES, OWN_INDICATORS, fmt_qty

VARIABLE_LINES = ["energy_chg", "duty", "other_levies"]
PRIVACY_NOTE = text.SENTENCES["tonnage.privacy"]
TEXT = text.table("tonnage")
WHAT = text.words("tonnage_what")


def min_periods() -> int:
    return int(OWN_INDICATORS["tonnage_min_periods"]["value"])


def range_margin() -> float:
    return OWN_INDICATORS["tonnage_range_margin"]["value"]


def _figure(amount, missing: list, quintals: float) -> dict:
    if missing:
        return {"available": False, "missing": missing}
    amount = r2(amount)                      # the amount as shown
    return {"available": True, "missing": [], "amount": amount,
            "value": r2(amount / quintals)}


def tonnage_row(r: dict, milling_charge: float = None) -> dict:
    """kind: 'per_quintal' | 'standby_cost' | 'not_entered' | 'zero_in_run_month'."""
    q = r["quintals"]
    fixed_missing = [k for k in ["fixed_chg"] if r[k] is None]
    var_missing = [k for k in VARIABLE_LINES if r[k] is None]
    fixed_amount = r["fixed_chg"]
    var_amount = None if var_missing else sum(r[k] for k in VARIABLE_LINES)
    out = {"month": r["month"], "type": r["type"], "quintals": q, "kind": None,
           "billing_unit": r["billing_unit"],
           "fixed": None, "variable": None, "units": None, "total_per_q": None,
           "milling_charge": None, "pct_of_charge": None,
           "standby_fixed": None, "standby_variable": None, "standby_missing": []}
    if not q:                                   # None or 0: nothing to divide by
        if r["type"] == "standby":
            out["kind"] = "standby_cost"
            out["standby_fixed"] = fixed_amount
            out["standby_variable"] = None if var_amount is None else r2(var_amount)
            out["standby_missing"] = fixed_missing + var_missing
        else:
            out["kind"] = "not_entered" if q is None else "zero_in_run_month"
        return out
    out["kind"] = "per_quintal"
    out["fixed"] = _figure(fixed_amount, fixed_missing, q)
    out["variable"] = _figure(var_amount, var_missing, q)
    out["units"] = {"available": True, "missing": [], "amount": r["units_billed"],
                    "value": r2(r["units_billed"] / q)}
    if out["fixed"]["available"] and out["variable"]["available"]:
        # from the two figures shown on screen, so a hand check agrees
        out["total_per_q"] = r2(out["fixed"]["value"] + out["variable"]["value"])
        if milling_charge is not None and r2(milling_charge) > 0:
            out["milling_charge"] = r2(milling_charge)
            out["pct_of_charge"] = r2(out["total_per_q"] / out["milling_charge"] * 100)
    return out


def tonnage_rows(rows: list, milling_charge: float = None) -> list:
    return [tonnage_row(r, milling_charge) for r in sorted(rows, key=lambda r: r["month"])]


def trend(trows: list) -> list:
    """Month-to-month series of the per-quintal figures, for months that have them."""
    return [{"month": t["month"],
             "fixed": t["fixed"]["value"] if t["fixed"]["available"] else None,
             "variable": t["variable"]["value"] if t["variable"]["available"] else None,
             "units": t["units"]["value"], "billing_unit": t["billing_unit"]}
            for t in trows if t["kind"] == "per_quintal"]


def unusual(trows: list, need: int = None, margin: float = None) -> list:
    """Our own indicator, on units billed per quintal only. One result per billing
    unit (kWh and kVAh months are never compared with each other). If fewer than
    `need` bill periods have the figure, nothing is flagged. Otherwise a month is
    flagged when its figure is beyond the highest (or lowest) of the mill's OTHER
    months by more than `margin`. There is no outside benchmark."""
    need = min_periods() if need is None else need
    margin = range_margin() if margin is None else margin
    out = []
    for unit in sorted({t["billing_unit"] for t in trows}):
        series = [(p["month"], p["units"]) for p in trend(trows) if p["billing_unit"] == unit]
        flags = []
        if len(series) >= need:
            for month, v in series:
                others = [x for m, x in series if m != month]
                lo, hi = min(others), max(others)
                direction = ("above" if v > hi * (1 + margin) else
                             "below" if v < lo * (1 - margin) else None)
                if direction:
                    flags.append({"month": month, "value": v, "direction": direction,
                                  "others": len(others), "lo": lo, "hi": hi, "unit": unit})
        out.append({"unit": unit, "periods": len(series), "need": need, "margin": margin,
                    "enough": len(series) >= need, "flags": flags})
    return out


def for_summary(trows: list, include: bool) -> list:
    """Tonnage figures for the printable summary: nothing unless the user ticked the box."""
    return list(trows) if include is True else []


def _names(fields: list, lang: str) -> str:
    return ", ".join(FIELD_NAMES[lang][f] for f in fields)


def explain_tonnage(trows: list, lang: str = "te") -> list:
    t, what, out = TEXT[lang], WHAT[lang], []
    for x in trows:
        m = x["month"]
        if x["kind"] == "not_entered":
            for which in ("fixed", "variable"):
                out.append(t["na"].format(month=m, what=what[which],
                                          fields=_names(["quintals"], lang)))
        elif x["kind"] == "zero_in_run_month":
            out.append(t["zero"].format(month=m))
        elif x["kind"] == "standby_cost":
            if x["standby_missing"]:
                out.append(t["standby_na"].format(month=m,
                                                  fields=_names(x["standby_missing"], lang)))
            else:
                out.append(t["standby"].format(month=m, fixed=x["standby_fixed"],
                                               variable=x["standby_variable"]))
        else:
            for which in ("fixed", "variable"):
                f = x[which]
                if f["available"]:
                    out.append(t[which].format(month=m, q_s=fmt_qty(x["quintals"]), **f))
                else:
                    out.append(t["na"].format(month=m, what=what[which],
                                              fields=_names(f["missing"], lang)))
            out.append(t["units"].format(month=m, value=x["units"]["value"],
                                         amount_s=fmt_qty(x["units"]["amount"]),
                                         unit=x["billing_unit"], q_s=fmt_qty(x["quintals"])))
            if x["pct_of_charge"] is not None:
                out.append(t["charge"].format(month=m, total=x["total_per_q"],
                                              charge=x["milling_charge"],
                                              pct_s=fmt_qty(x["pct_of_charge"])))
    return out


def explain_unusual(u: list, lang: str = "te") -> list:
    t, out = TEXT[lang], []
    for x in u:
        m_s = fmt_qty(x["margin"] * 100)
        if not x["enough"]:
            out.append(t["flag_wait"].format(unit=x["unit"], n=x["periods"], need=x["need"]))
        elif not x["flags"]:
            out.append(t["flag_none"].format(unit=x["unit"], m_s=m_s, n=x["periods"]))
        else:
            out += [t["flag_" + f["direction"]].format(m_s=m_s, **f) for f in x["flags"]]
    return out
