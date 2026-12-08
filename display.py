"""Tables for the results page, built from analyse() rows. Pure functions.
A figure that could not be worked out is shown as 'not available' with the
fields that were not entered; it is never shown as blank, zero or an estimate.

Every column header and cell word comes from text.py, in the language asked
for (English by default). Nothing user-visible is written in this file.
"""
import text
from engine import FIELD_NAMES, fmt_qty

# English cell words, kept as names for tests and callers.
NA = text.w("sum.na", "en")
MATCH, MISMATCH = text.w("sum.match", "en"), text.w("sum.mismatch", "en")
MISMATCH_TARIFF = text.w("tbl.mismatch_tariff", "en")
OUTSIDE_YEAR = text.w("tbl.outside_year", "en")


def _t(lang: str):
    return lambda key, **values: text.t(key, lang, **values)


def money(x, lang: str = "en") -> str:
    return text.w("sum.na", lang) if x is None else f"{x:,.2f}"


def _missing(fields: list, lang: str) -> str:
    return text.t("tbl.na_missing", lang,
                  fields=", ".join(FIELD_NAMES[lang][f] for f in fields))


def na_reason(r: dict, what: str, lang: str = "en") -> str:
    if r["missing"][what]:
        return _missing(r["missing"][what], lang)
    if r["zero"].get(what):
        return text.t("tbl.na_zero", lang, field=FIELD_NAMES[lang][r["zero"][what]])
    return text.w("sum.na", lang)


def status(r: dict, what: str, ok, lang: str = "en") -> str:
    if ok is None:
        return na_reason(r, what, lang)
    return text.w("sum.match" if ok else "sum.mismatch", lang)


def yes_no(flag, lang: str) -> str:
    return text.w("sum.yes" if flag else "tbl.no", lang)


def month_type(kind: str, lang: str) -> str:
    return text.w(f"tbl.type_{kind}", lang)


def checks_table(rows: list, lang: str = "en") -> list:
    """Step 3: the three checks on each bill, one row per month."""
    t, out = _t(lang), []
    for r in rows:
        u = r["billing_unit"]
        out.append({
            t("sum.col_month"): r["month"],
            t("sum.col_reading"): status(r, "units", r["units_ok"], lang),
            t("tbl.from_readings"): t("sum.na") if r["units_calc"] is None
            else f"{fmt_qty(r['units_calc'])} {u}",
            t("tbl.billed"): f"{fmt_qty(r['units_billed'])} {u}",
            t("sum.col_total"): status(r, "total", r["total_ok"], lang),
            t("tbl.sum_lines"): money(r["total_sum"], lang),
            t("tbl.printed_total"): money(r["total"], lang),
            t("sum.col_gap"): money(r["total_gap"], lang),
            t("tbl.pf_long"): na_reason(r, "pf", lang) if r["pf"] is None else f"{r['pf']:.3f}",
        })
    return out


def seasonal_table(rows: list, lang: str = "en") -> list:
    t, out = _t(lang), []
    for r in rows:
        d = r["diff"]
        out.append({
            t("sum.col_month"): r["month"],
            t("tbl.type"): month_type(r["type"], lang),
            t("sum.col_units"): f"{fmt_qty(r['units_billed'])} {r['billing_unit']}",
            t("tbl.normal"): money(r["normal"], lang),
            t("tbl.off"): money(r["off"], lang),
            t("tbl.diff"): money(d, lang),
            t("tbl.off_would"): t("tbl.lower") if d > 0 else t("tbl.higher_caps") if d < 0
            else t("tbl.same"),
            t("tbl.short_run"): yes_no(r["short_run"], lang),
        })
    return out


def plan_table(plan: dict, lang: str = "en") -> list:
    """Step 4: month by month under the season the owner chose."""
    t, out = _t(lang), []
    for r in plan["rows"]:
        u = r["billing_unit"]
        why, mark = [], ""
        if r["off_higher"]:
            if "demand" in r["reasons"]:
                why.append(t("tbl.why_demand", recorded_s=fmt_qty(r["recorded"]),
                             pct_s=fmt_qty(r["floor_pct"]), limit_s=fmt_qty(r["limit"])))
            if "units" in r["reasons"]:
                why.append(t("tbl.why_units", units_s=fmt_qty(r["units"]), unit=u,
                             be_s=fmt_qty(r["break_even"])))
            mark = t("tbl.higher_by", amount=r["higher_by"])
        out.append({
            t("sum.col_month"): r["month"],
            t("tbl.billed_as"): t("tbl.in_season") if r["in_season"] else t("tbl.off_season"),
            t("tbl.marked_off"): yes_no(r["declared_off"], lang),
            t("tbl.type"): month_type(r["type"], lang),
            t("sum.col_units"): f"{fmt_qty(r['units'])} {u}",
            t("tbl.normal"): money(r["normal"], lang),
            t("tbl.off"): money(r["off"], lang),
            t("tbl.chosen"): money(r["chosen"], lang),
            t("tbl.higher_month"): mark,
            t("tbl.reason"): "; ".join(why),
            t("tbl.short_run"): yes_no(r["short_run"], lang),
            t("tbl.extra_fixed"): "" if r["extra_fixed"] is None else money(r["extra_fixed"], lang),
        })
    return out


def _cover(months_loaded: int, partial: bool, lang: str) -> str:
    return (text.t("tbl.partial", lang, n=months_loaded) if partial
            else text.w("tbl.full_year", lang))


def plan_totals(plan: dict, lang: str = "en") -> list:
    t, d = _t(lang), plan["diff"]
    return [{
        t("tbl.covers"): _cover(plan["months_loaded"], plan["partial"], lang),
        t("tbl.no_decl"): money(plan["total_none"], lang),
        t("tbl.decl"): money(plan["total_declared"], lang),
        t("tbl.diff"): money(abs(d), lang),
        t("tbl.total_is"): t("tbl.lower") if d > 0 else t("tbl.higher") if d < 0 else t("tbl.same"),
    }]


def groups_table(g: dict, lang: str = "en") -> list:
    """Step 5: yearly totals for standby months and run months, kept apart."""
    t = _t(lang)
    cover = _cover(g["months_loaded"], g["partial"], lang)

    def printed(x, missing, field):
        if missing:
            return t("tbl.na_for", what=FIELD_NAMES[lang][field], months=", ".join(missing))
        return money(x, lang)

    out = []
    for key in ("standby", "run"):
        x = g[key]
        out.append({
            t("sum.col_group"): t(f"tbl.g_{key}"),
            t("tbl.covers"): cover,
            t("tbl.n_months"): x["n"],
            t("sum.col_which"): ", ".join(x["months"]) or t("sum.none"),
            t("sum.col_units"): "; ".join(f"{fmt_qty(v)} {u}" for u, v in x["units"].items())
            or t("sum.none"),
            t("sum.col_fixed_printed"): printed(x["fixed_printed"], x["fixed_missing"], "fixed_chg"),
            t("sum.col_energy_printed"): printed(x["energy_printed"], x["energy_missing"],
                                                 "energy_chg"),
            t("tbl.fixed_reading"): money(x["normal_demand"], lang),
            t("tbl.energy_reading"): money(x["normal_energy"], lang),
        })
    return out


def tod_result(rc: dict, lang: str = "en") -> str:
    t, c, u = _t(lang), rc["tod_check"], rc["billing_unit"]
    if c is None:
        return t("tbl.tod_none")
    if not c["available"]:
        return _missing(c["missing"], lang)
    return t("tbl.tod_figures", status=t("sum.match" if c["ok"] else "sum.mismatch"),
             sum_s=fmt_qty(c["sum"]), billed_s=fmt_qty(c["billed"]), unit=u)


def recompute_table(rcs: list, lang: str = "en") -> list:
    """Step 6: printed charges beside the charges recomputed from the tariff config."""
    t = _t(lang)

    def result(c):
        if not c["available"]:
            return _missing(c["missing"], lang)
        return t("sum.match") if c["ok"] else t("tbl.mismatch_tariff")

    def working(rc, which):
        if which == "fixed":
            w = f"{fmt_qty(rc['billing_demand'])} × {rc['demand_rate']:,.2f}"
            if rc["excess_demand"]:
                w += f" + {fmt_qty(rc['excess_demand'])} × {rc['excess_rate']:,.2f}"
            return w
        u = rc["billing_unit"]
        w = f"{fmt_qty(rc['energy_units'])} {u} × {rc['energy_rate']:,.2f}"
        if rc["min_energy_applied"]:
            w = t("tbl.min_working", working=w, billed=f"{fmt_qty(rc['units'])} {u}")
        return w

    out = []
    for rc in rcs:
        f, e = rc["fixed"], rc["energy"]
        out.append({
            t("sum.col_month"): rc["month"],
            t("tbl.recomputed_under"): t("tbl.rules_off") if rc["mode"] == "off"
            else t("tbl.rules_normal"),
            t("tbl.tariff_year"): t("tbl.outside_year") if rc["outside_tariff_year"]
            else t("tbl.within_year"),
            t("tbl.fixed_working"): working(rc, "fixed"),
            t("tbl.fixed_ours"): money(rc["fixed_calc"], lang),
            t("tbl.fixed_printed"): money(f.get("printed"), lang),
            t("tbl.fixed_result"): result(f),
            t("tbl.fixed_diff"): money(f.get("diff"), lang),
            t("tbl.energy_working"): working(rc, "energy"),
            t("tbl.energy_ours"): money(rc["energy_calc"], lang),
            t("tbl.energy_printed"): money(e.get("printed"), lang),
            t("tbl.energy_result"): result(e),
            t("tbl.energy_diff"): money(e.get("diff"), lang),
            t("tbl.tod_entered"): t("tbl.tod_yes") if rc["tod"] else t("tbl.no"),
            t("tbl.tod_vs"): tod_result(rc, lang),
        })
    return out


def tonnage_table(trows: list, lang: str = "en") -> list:
    """Step 7: fixed and variable electricity cost per quintal, month by month."""
    t = _t(lang)

    def fig(x, row):
        if row["kind"] == "standby_cost":
            return t("tbl.standby_see")
        if row["kind"] == "not_entered":
            return _missing(["quintals"], lang)
        if row["kind"] == "zero_in_run_month":
            return t("tbl.na_paddy_zero")
        if not x["available"]:
            return _missing(x["missing"], lang)
        return money(x["value"], lang)

    def standby(value, row, fields):
        if row["kind"] != "standby_cost":
            return ""
        miss = [f for f in row["standby_missing"] if f in fields]
        return _missing(miss, lang) if miss else money(value, lang)

    with_charge = any(x["milling_charge"] is not None for x in trows)
    out = []
    for row in trows:
        line = {
            t("sum.col_month"): row["month"],
            t("tbl.type"): month_type(row["type"], lang),
            t("sum.col_paddy"): t("sum.not_entered") if row["quintals"] is None
            else fmt_qty(row["quintals"]),
            t("tbl.fixed_q"): fig(row["fixed"], row),
            t("tbl.var_q"): fig(row["variable"], row),
            t("tbl.units_q"): f"{row['units']['value']:,.2f} {row['billing_unit']}"
            if row["kind"] == "per_quintal" else fig(None, row),
            t("tbl.standby_fixed"): standby(row["standby_fixed"], row, ["fixed_chg"]),
            t("tbl.standby_var"): standby(row["standby_variable"], row,
                                          ["energy_chg", "duty", "other_levies"]),
        }
        if with_charge:
            has = row["pct_of_charge"] is not None
            line[t("tbl.elec_q")] = money(row["total_per_q"], lang) if has else ""
            line[t("tbl.milling")] = money(row["milling_charge"], lang) if has else ""
            line[t("sum.col_pct")] = f"{fmt_qty(row['pct_of_charge'])}%" if has else ""
        out.append(line)
    return out
