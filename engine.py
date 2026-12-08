import re
from decimal import ROUND_HALF_UP, Decimal
from dataclasses import dataclass, fields

import text


def r2(x: float) -> float:
    """Round to two decimals the way a person does by hand: halves go up
    (5.625 -> 5.63). Python's round() would give 5.62 for that figure."""
    return float(Decimal(repr(float(x))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
from typing import Optional


def field_ref(name: str, lang: str) -> str:
    """How a message names a bill field. English messages use the CSV column name;
    Telugu messages give the Telugu name with the CSV column name beside it, since
    column names in a CSV file stay in English."""
    if lang == "en":
        return str(name)
    return f"{text.w('field.' + str(name), lang)} ({name})"


class BillError(ValueError):
    """A bill (or a season) this tool cannot process. It carries the key of a
    message template in text.py and the values to fill in, so the reason can be
    shown in either language. str(error) is the English message."""

    def __init__(self, key: str, **params):
        self.key, self.params = key, params
        super().__init__(self.text("en"))

    def text(self, lang: str = "en") -> str:
        p = dict(self.params)
        if "field" in p:
            p["field"] = field_ref(p["field"], lang)
        if "fields" in p:
            p["fields"] = ", ".join(field_ref(f, lang) for f in p["fields"])
        if isinstance(p.get("message"), BillError):
            p["message"] = p["message"].text(lang)
        return text.s("err." + self.key, lang, **p)


# ---------------------------------------------------------------------------
# Tariff config: APERC Retail Supply Tariff Order FY 2026-27, Chapter XI,
# as read by the team. This is the ONLY place a rate or rule value may live.
# Every value carries the page it was read from and a verified flag.
#   page: None      -> the team has not yet given a source page for this value
#   verified: False -> not yet re-checked against the PDF (flip by hand only)
# ---------------------------------------------------------------------------
TARIFF = {
    "LT": {   # LT industry, contracted load up to 75 kW
        "max_contracted": {"value": 75.0, "page": None, "verified": False,
                           "what": "Largest contracted load (kW) this tool covers"},
        "demand_rate": {"value": 75.0, "page": None, "verified": False,
                        "what": "Fixed charge, Rs per kW"},
        "floor": {"value": 1.00, "page": "pp. 175, 184", "verified": False,
                  "what": "Billing demand floor, share of contracted load"},
        "energy": {"value": 6.70, "page": None, "verified": False,
                   "what": "Energy charge, Rs per unit"},
        "demand_rate_off": {"value": 75.0, "page": "pp. 183-184, clause 1.3.2", "verified": False,
                            "what": "Off-season fixed charge, Rs per kW"},
        "floor_off": {"value": 0.30, "page": "pp. 183-184, clause 1.3.2", "verified": False,
                      "what": "Off-season billing demand floor, share of contracted load"},
        "energy_off": {"value": 7.45, "page": "pp. 183-184, clause 1.3.2", "verified": False,
                       "what": "Off-season energy charge, Rs per unit"},
    },
    "HT11": {  # HT industry at 11 kV, normal-hours rate (time-of-day out of scope)
        "demand_rate": {"value": 475.0, "page": None, "verified": False,
                        "what": "Demand charge, Rs per kVA"},
        "floor": {"value": 0.80, "page": "pp. 208, 218, clause 6.4", "verified": False,
                  "what": "Billing demand floor, share of contracted demand"},
        "energy": {"value": 6.30, "page": None, "verified": False,
                   "what": "Energy charge, Rs per kVAh, normal hours"},
        "min_units_per_kva": {"value": 50.0, "page": "p. 208", "verified": False,
                              "what": "Minimum energy, kVAh per kVA of billing demand"},
        "excess_multiplier": {"value": 2.0, "page": "p. 218, clause 6.6", "verified": False,
                              "what": "Demand-rate multiple on demand above contracted"},
        "demand_rate_off": {"value": 475.0, "page": "p. 208, clause 4.3.2", "verified": False,
                            "what": "Off-season demand charge, Rs per kVA"},
        "floor_off": {"value": 0.30, "page": "p. 208, clause 4.3.2", "verified": False,
                      "what": "Off-season billing demand floor, share of contracted demand"},
        "energy_off": {"value": 7.65, "page": "p. 208, clause 4.3.2", "verified": False,
                       "what": "Off-season energy charge, Rs per kVAh"},
    },
}
# The tariff year this config was read for: FY 2026-27, 1 April 2026 to 31 March 2027.
TARIFF_YEAR = {"label": "FY 2026-27", "first_month": "2026-04", "last_month": "2027-03"}

# Seasonal-declaration rules, common to LT and HT.
SEASON_RULES = {
    "min_months": {"value": 3.0, "page": "pp. 184, 208-209", "verified": False,
                   "what": "Shortest season that can be declared, continuous months"},
}

# Rules that carry no number but shape what the tool does.
TARIFF_NOTES = [
    {"what": "ASSUMPTION: for a bill month outside FY 2026-27 (April 2026 to March 2027) "
             "the same rates are used; rates assumed unchanged",
     "page": None, "source": "our assumption, not from the order", "verified": False},
    {"what": "The season is declared in advance; every month outside it is billed "
             "as off-season",
     "page": "pp. 184, 208-209", "verified": False},
    {"what": "A change of season needs one month's notice",
     "page": "p. 184 (LT), pp. 208-209 (HT)", "verified": False},
    {"what": "A change of season is allowed twice a year",
     "page": "p. 184 (LT), pp. 208-209 (HT)", "verified": False},
    {"what": "Tariffs exclude electricity duty, FPPCA and true-up "
             "(these are read from each bill, never computed)",
     "page": "p. 175", "verified": False},
]
# Our own indicators. These are NOT from the tariff order: the team chose them.
# Configurable here, and per run through the lf_limit argument.
OWN_INDICATORS = {
    "short_run_load_factor": {
        "value": 0.05,
        "what": "Short run: recorded demand above the off-season floor, with units below "
                "this share of (recorded demand x 24 hours x billing days)",
        "source": "our own indicator, not from the tariff order"},
    "tonnage_min_periods": {
        "value": 6,
        "what": "Bill periods with tonnage needed before any month is flagged as unusual",
        "source": "our own indicator, not from the tariff order"},
    "tonnage_range_margin": {
        "value": 0.25,
        "what": "A per-quintal figure is flagged when it is beyond the highest or lowest "
                "of the mill's own other months by more than this share",
        "source": "our own indicator, not from the tariff order"},
}
MIN_ENERGY_IN_OFFSEASON = False   # unconfirmed for FY 2026-27; keep off

BILLING_UNITS = ("kWh", "kVAh")
REQUIRED_UNIT = {"HT11": "kVAh"}   # LT: either unit, as printed on the bill
TOLERANCE = 1.0                    # allowed rounding gap in unit and rupee checks


def tv(conn: str, key: str):
    """A tariff value, or None when the config has no such rule for this connection."""
    entry = TARIFF[conn].get(key)
    return None if entry is None else entry["value"]


def tariff_table() -> list:
    return [{"conn": conn, "key": key, "what": e["what"], "value": e["value"],
             "page": e["page"], "verified": e["verified"]}
            for conn, vals in {**TARIFF, "all": SEASON_RULES}.items()
            for key, e in vals.items()]


def tariff_display(lang: str = "en") -> list:
    """Tariff values and notes for the screen. A missing page stays visible."""
    w = lambda key: text.w(key, lang)
    rows = [dict(r, rule=w(f"rule.{r['conn']}.{r['key']}")) for r in tariff_table()]
    rows += [dict(n, conn="all", value=None, rule=w(f"rule.note.{i}"))
             for i, n in enumerate(TARIFF_NOTES, 1)]

    def page(r):
        if r.get("source"):
            return w("sum.assumption_source")
        return r["page"] or w("sum.page_none")

    return [{w("sum.col_conn"): w("sum.conn_all") if r["conn"] == "all" else r["conn"],
             w("sum.col_rule"): r["rule"],
             w("sum.col_value"): "" if r["value"] is None else f"{r['value']:g}",
             w("sum.col_page"): page(r),
             w("tbl.verified_long"): w("sum.yes") if r["verified"] else w("sum.not_yet")}
            for r in rows]


@dataclass
class Bill:
    month: str                 # e.g. "2026-07"
    days: int
    conn: str                  # "LT" or "HT11"
    contracted: float          # kW (LT) or kVA (HT)
    recorded: float            # recorded maximum demand, same unit
    units: float               # the quantity the bill charges energy on, as printed
    billing_unit: Optional[str] = None   # "kWh" or "kVAh", read from the bill; required
    declared_off: bool = False
    prev_reading: Optional[float] = None
    pres_reading: Optional[float] = None
    mf: Optional[float] = None       # never assumed; type 1 if the bill shows 1
    kwh: Optional[float] = None    # optional; power-factor display and cross-check only
    kvah: Optional[float] = None   # optional; power-factor display and cross-check only
    tod_peak: Optional[float] = None      # time-of-day units as printed: stored and
    tod_offpeak: Optional[float] = None   # shown, never priced (time-of-day rates are
    tod_normal: Optional[float] = None    # out of scope)
    fixed_chg: Optional[float] = None    # charge lines: None means "not entered",
    energy_chg: Optional[float] = None   # which is never treated as zero
    duty: Optional[float] = None
    other_levies: Optional[float] = None
    arrears: Optional[float] = None
    late_fee: Optional[float] = None
    adjustments: Optional[float] = None
    total: Optional[float] = None
    quintals: Optional[float] = None   # optional, entered by the owner
    synthetic: bool = False            # True for made-up demo data; shown on screen


def validate(b: Bill) -> None:
    """Refuse, with a clear message, any bill outside what this tool handles."""
    if b.conn not in TARIFF:
        raise BillError("conn", conn=b.conn, supported=", ".join(TARIFF))
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(b.month)):
        raise BillError("month", month=b.month)
    if b.billing_unit is None:
        raise BillError("unit_missing")
    if b.billing_unit not in BILLING_UNITS:
        raise BillError("unit_unknown", unit=b.billing_unit)
    need = REQUIRED_UNIT.get(b.conn)
    if need and b.billing_unit != need:
        raise BillError("unit_needed", conn=b.conn, need=need, unit=b.billing_unit)
    limit = tv(b.conn, "max_contracted")
    if limit is not None and b.contracted > limit:
        raise BillError("above_limit", conn=b.conn, limit_s=f"{limit:g}",
                        contracted_s=f"{b.contracted:g}")
    if b.days <= 0:
        raise BillError("days")
    if b.contracted <= 0:
        raise BillError("contracted")
    if b.recorded < 0 or b.units < 0:
        raise BillError("negative")


def billing_demand(b: Bill, off: bool) -> float:
    return max(b.recorded, tv(b.conn, "floor_off" if off else "floor") * b.contracted)


def structure_cost(b: Bill, off: bool) -> dict:
    """Fixed/demand + energy under the tariff. Excludes duty, levies, customer charge."""
    validate(b)
    rate = tv(b.conn, "demand_rate_off" if off else "demand_rate")
    bd = billing_demand(b, off)
    demand = bd * rate
    mult = tv(b.conn, "excess_multiplier")
    if mult is not None and b.recorded > b.contracted:
        # billing demand already charges the excess once; add the rest of the multiple
        demand += (b.recorded - b.contracted) * rate * (mult - 1)
    units = b.units
    min_per = tv(b.conn, "min_units_per_kva")
    if min_per is not None and (not off or MIN_ENERGY_IN_OFFSEASON):
        units = max(units, min_per * bd)
    energy = units * tv(b.conn, "energy_off" if off else "energy")
    # The total is the sum of the two figures as shown (two decimals each), so a
    # hand check of the displayed figures gives the same answer.
    demand, energy = r2(demand), r2(energy)
    return {"billing_demand": bd, "demand": demand, "energy": energy, "energy_units": units,
            "billing_unit": b.billing_unit, "total": r2(demand + energy)}


CHARGE_LINES = ["fixed_chg", "energy_chg", "duty", "other_levies",
                "arrears", "late_fee", "adjustments"]


def _missing(b: Bill, names: list) -> list:
    return [n for n in names if getattr(b, n) is None]


def _na(missing: list, zero: str = None) -> dict:
    """A check or figure that cannot be given, with the fields that were not entered
    (or the entered field that is zero and makes the figure undefined)."""
    return {"available": False, "missing": missing, "zero": zero}


def check_units(b: Bill) -> dict:
    """(present reading - previous reading) x multiplying factor vs billed units."""
    miss = _missing(b, ["prev_reading", "pres_reading", "mf"])
    if miss:
        return _na(miss)
    calc = (b.pres_reading - b.prev_reading) * b.mf
    return {"available": True, "missing": [], "calc": calc, "billed": b.units,
            "ok": abs(calc - b.units) <= TOLERANCE}


def check_billing_qty(b: Bill):
    """If the separate kWh/kVAh field for the billing unit is filled, it must equal
    `units`. A mismatch is reported; neither value is picked silently."""
    other = b.kwh if b.billing_unit == "kWh" else b.kvah
    if other is None:
        return None
    return {"field": other, "billed": b.units, "ok": abs(other - b.units) <= TOLERANCE}


def check_total(b: Bill) -> dict:
    """Sum of the printed charge lines vs the printed total."""
    miss = _missing(b, CHARGE_LINES + ["total"])
    if miss:
        return _na(miss)
    # gap = printed total as shown - sum as shown; "matches" is judged on that gap
    s = r2(sum(getattr(b, n) for n in CHARGE_LINES))
    gap = r2(r2(b.total) - s)
    return {"available": True, "missing": [], "sum": s, "gap": gap,
            "ok": abs(gap) <= TOLERANCE}


def bill_split(b: Bill) -> dict:
    """The printed bill split into fixed, energy, levies and non-current items."""
    miss = _missing(b, CHARGE_LINES + ["total"])
    if miss:
        return _na(miss)
    return {"available": True, "missing": [], "fixed": b.fixed_chg, "energy": b.energy_chg,
            "levies": b.duty + b.other_levies,
            "noncurrent": b.arrears + b.late_fee + b.adjustments, "total": b.total}


def power_factor(b: Bill) -> dict:
    """Only when kWh and kVAh are both entered."""
    miss = _missing(b, ["kwh", "kvah"])
    if miss:
        return _na(miss)
    if b.kvah == 0:
        return _na([], zero="kvah")
    return {"available": True, "missing": [], "pf": round(b.kwh / b.kvah, 3)}


def month_type(b: Bill) -> str:
    return "standby" if b.recorded <= tv(b.conn, "floor_off") * b.contracted else "run"


def short_run_threshold() -> float:
    return OWN_INDICATORS["short_run_load_factor"]["value"]


def load_factor(b: Bill):
    """Units as a share of what the recorded demand would give running every hour
    of the billing period. None when no demand was recorded."""
    if b.recorded <= 0:
        return None
    return b.units / (b.recorded * 24 * b.days)


def short_run(b: Bill, lf_limit: float = None) -> bool:
    """Our own indicator, not a tariff term: a run month (recorded demand above the
    off-season floor) whose use is below the chosen load-factor threshold."""
    if lf_limit is None:
        lf_limit = short_run_threshold()
    if month_type(b) != "run":
        return False
    return load_factor(b) < lf_limit


def analyse(bills: list, lf_limit: float = None) -> list:
    if lf_limit is None:
        lf_limit = short_run_threshold()
    rows = []
    for b in bills:
        # Seasonal comparison needs only conn, contracted, recorded, units, billing_unit.
        n, o = structure_cost(b, False), structure_cost(b, True)
        s, u, q, t = bill_split(b), check_units(b), check_billing_qty(b), check_total(b)
        p = power_factor(b)
        rows.append({
            "month": b.month, "type": month_type(b), "declared_off": b.declared_off,
            "synthetic": b.synthetic,
            "fixed": s.get("fixed"), "energy": s.get("energy"), "levies": s.get("levies"),
            "noncurrent": s.get("noncurrent"), "total": b.total,
            "units_billed": b.units, "billing_unit": b.billing_unit,
            "prev_reading": b.prev_reading, "pres_reading": b.pres_reading, "mf": b.mf,
            "units_ok": u.get("ok"), "units_calc": u.get("calc"),
            "qty_ok": None if q is None else q["ok"],
            "qty_field": None if q is None else q["field"],
            "total_ok": t.get("ok"), "total_gap": t.get("gap"), "total_sum": t.get("sum"),
            "pf": p.get("pf"),
            "normal": n["total"], "off": o["total"],
            "diff": r2(n["total"] - o["total"]),   # > 0: off-season billing is lower
            "normal_demand": n["demand"], "normal_energy": n["energy"],
            "off_demand": o["demand"], "off_energy": o["energy"],
            "fixed_chg": b.fixed_chg, "energy_chg": b.energy_chg,   # as printed, or None
            "short_run": short_run(b, lf_limit), "load_factor": load_factor(b),
            "short_run_threshold": lf_limit,
            "recorded": b.recorded, "floor_pct": tv(b.conn, "floor_off") * 100,
            "limit30": r2(tv(b.conn, "floor_off") * b.contracted),
            "duty": b.duty, "other_levies": b.other_levies,     # as printed, or None
            "quintals": b.quintals,   # paddy milled; session only (see tonnage.py)
            # for each check or figure: the fields it needs that were not entered
            "missing": {"split": s["missing"], "units": u["missing"], "total": t["missing"],
                        "pf": p["missing"]},
            # an entered zero that makes the figure undefined
            "zero": {"pf": p.get("zero")},
        })
    return rows


# ---------------------------------------------------------------------------
# Reading rows (from CSV or a form) into bills, with plain-language refusals
# ---------------------------------------------------------------------------
_FIELDS = {f.name: f for f in fields(Bill)}
_TEXT_FIELDS = {"month", "conn", "billing_unit"}
_BOOL_FIELDS = {"declared_off", "synthetic"}
_REQUIRED = ["month", "days", "conn", "contracted", "recorded", "units", "billing_unit"]
_TRUE, _FALSE = {"true", "1", "1.0", "yes"}, {"false", "0", "0.0", "no"}


def _blank(v) -> bool:
    return v is None or v != v or (isinstance(v, str) and not v.strip())


def bill_from_record(rec: dict) -> Bill:
    unknown = [k for k in rec if k not in _FIELDS]
    if unknown:
        raise BillError("unknown_columns", columns=", ".join(map(str, unknown)),
                        allowed=", ".join(_FIELDS))
    missing = [k for k in _REQUIRED if _blank(rec.get(k))]
    if missing:
        raise BillError("missing_required", fields=missing)
    kw = {}
    for k, v in rec.items():
        if _blank(v):
            continue
        if k in _TEXT_FIELDS:
            kw[k] = str(v).strip()
        elif k in _BOOL_FIELDS:
            s = str(v).strip().lower()
            if s not in _TRUE | _FALSE:
                raise BillError("not_bool", field=k, value=v)
            kw[k] = s in _TRUE
        else:
            try:
                num = float(v)
            except (TypeError, ValueError):
                raise BillError("not_number", field=k, value=v) from None
            if k == "days":
                if num != int(num):
                    raise BillError("days_whole", field=k, value=v)
                num = int(num)
            kw[k] = num
    b = Bill(**kw)
    validate(b)
    return b


def bills_from_records(records: list) -> tuple:
    """Returns (bills, errors). Fully empty rows are skipped; any other problem
    becomes a message naming the row, and that row is not analysed."""
    bills, errors = [], []
    for i, rec in enumerate(records, start=1):
        if all(_blank(v) for v in rec.values()):
            continue
        try:
            bills.append(bill_from_record(rec))
        except BillError as e:
            label = rec.get("month")
            row = (BillError("row_plain", i=i, message=e) if _blank(label)
                   else BillError("row", i=i, month=label, message=e))
            errors.append(str(row))
    return bills, errors


# ---------------------------------------------------------------------------
# Explanations: templates filled with computed values. No language model.
# Rupee amounts always carry two decimals so text and table match exactly.
# ---------------------------------------------------------------------------
# All wording lives in text.py (one entry per sentence, Telugu and English side by side).
TEXT = text.table("bill")
WHAT = text.words("what")
FIELD_NAMES = text.words("field")


def fmt_qty(x) -> str:
    """A non-rupee quantity (units, kW): up to two decimals, no padding zeros."""
    if x is None:
        return ""
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def not_available(r: dict, what: str, lang: str):
    """The 'not available' sentence for one check or figure, or None if it is available."""
    names = FIELD_NAMES[lang]
    if r["missing"][what]:
        return TEXT[lang]["na"].format(
            what=WHAT[lang][what], fields=", ".join(names[f] for f in r["missing"][what]))
    if r["zero"].get(what):
        return TEXT[lang]["na_zero"].format(what=WHAT[lang][what], fields=names[r["zero"][what]])
    return None


def explain(r: dict, lang: str = "te") -> list:
    """Sentences built only from computed values. No language model involved.
    Always in the same order: split, reading check, quantity cross-check (only on a
    mismatch), total check, seasonal comparison, short run, power factor.
    Cost per quintal is in tonnage.py, kept apart because tonnage is session-only."""
    t = TEXT[lang]
    v = dict(r, absdiff=abs(r["diff"]),
             units_billed_s=fmt_qty(r["units_billed"]), units_calc_s=fmt_qty(r["units_calc"]),
             qty_field_s=fmt_qty(r["qty_field"]), recorded_s=fmt_qty(r["recorded"]),
             limit30_s=fmt_qty(r["limit30"]), prev_s=fmt_qty(r["prev_reading"]),
             pres_s=fmt_qty(r["pres_reading"]), mf_s=fmt_qty(r["mf"]),
             pct_s=fmt_qty(r["floor_pct"]), thr_s=fmt_qty(r["short_run_threshold"] * 100),
             lf_s=fmt_qty(None if r["load_factor"] is None else r["load_factor"] * 100))

    def line(what, key):
        return not_available(r, what, lang) or t[key].format(**v)

    out = [line("split", "split"),
           line("units", "units_ok" if r["units_ok"] else "units_bad")]
    if r["qty_ok"] is False:
        out.append(t["qty_bad"].format(**v))
    out.append(line("total", "total_ok" if r["total_ok"] else "total_bad"))
    key = "off_lower" if r["diff"] > 0 else "off_higher" if r["diff"] < 0 else "off_same"
    out.append(t[key].format(**v))
    if r["short_run"]:
        out.append(t["short_run"].format(**v))
    out.append(line("pf", "pf"))
    return out
