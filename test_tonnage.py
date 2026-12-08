"""Step 7: optional tonnage and electricity cost per quintal of paddy milled."""
import inspect
import re

import pytest

import entry as en
import tonnage as tn
from display import NA, tonnage_table
from engine import OWN_INDICATORS, Bill, analyse, explain

ZERO = dict(duty=0, other_levies=0, arrears=0, late_fee=0, adjustments=0)


def lt(month, recorded, units, **kw):
    return Bill(month=month, days=30, conn="LT", contracted=75, recorded=recorded,
                units=units, billing_unit="kWh", **kw)


def run_month(month, quintals, fixed=5625, energy=134000, duty=1200, levies=800):
    return lt(month, 70, 20000, quintals=quintals, fixed_chg=fixed, energy_chg=energy,
              duty=duty, other_levies=levies)


def rows_for(*bills, charge=None):
    return tn.tonnage_rows(analyse(list(bills)), charge)


def numbers(text):
    return re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", text)


# --- the field ------------------------------------------------------------------

def test_field_label_says_paddy_milled_in_this_bill_period():
    assert en.FIELD_LABELS["quintals"] == "Paddy milled in this bill period (quintals)"
    assert "quintals" not in en.REQUIRED_FIELDS


def test_tonnage_is_optional_per_bill():
    t = rows_for(run_month("2026-04", 8000), lt("2026-05", 70, 20000, fixed_chg=5625))
    assert [x["kind"] for x in t] == ["per_quintal", "not_entered"]


# --- two separate figures from the printed charges --------------------------------

def test_fixed_and_variable_cost_per_quintal_are_separate_figures():
    t = rows_for(run_month("2026-04", 8000))[0]
    assert t["fixed"] == {"available": True, "missing": [], "amount": 5625, "value": 0.7}
    assert t["variable"]["amount"] == 134000 + 1200 + 800 == 136000
    assert t["variable"]["value"] == 17.0                    # energy + duty + other levies
    assert t["total_per_q"] == round(141625 / 8000, 2) == 17.7
    row = tonnage_table([t])[0]
    assert (row["Fixed cost per quintal (₹)"], row["Variable cost per quintal (₹)"]) == \
        ("0.70", "17.00")
    lines = tn.explain_tonnage([t], "en")
    assert lines == [
        "2026-04: fixed electricity cost per quintal ₹0.70 (printed fixed charge ₹5,625.00 ÷ "
        "8,000 quintals of paddy milled).",
        "2026-04: variable electricity cost per quintal ₹17.00 (printed energy charge, duty "
        "and other levies ₹136,000.00 ÷ 8,000 quintals of paddy milled).",
        "2026-04: units billed per quintal 2.50 kWh (20,000 kWh ÷ 8,000 quintals of paddy "
        "milled)."]


def test_figures_use_printed_charges_not_our_reading():
    t = rows_for(run_month("2026-04", 1000, fixed=9999, energy=50000, duty=0, levies=0))[0]
    assert t["fixed"]["value"] == 10.0 and t["variable"]["value"] == 50.0


def test_one_figure_can_be_available_while_the_other_names_its_missing_field():
    t = rows_for(lt("2026-04", 70, 20000, quintals=8000, fixed_chg=5625, energy_chg=134000))[0]
    assert t["fixed"]["available"] and t["fixed"]["value"] == 0.7
    assert t["variable"] == {"available": False, "missing": ["duty", "other_levies"]}
    assert t["total_per_q"] is None
    assert tonnage_table([t])[0]["Variable cost per quintal (₹)"] == \
        f"{NA} (not entered: electricity duty, other levies)"
    assert tn.explain_tonnage([t], "en")[1] == (
        "2026-04: Variable electricity cost per quintal: not available. Not entered: "
        "electricity duty, other levies.")


def test_run_month_without_tonnage_is_not_available_never_estimated():
    t = rows_for(run_month("2026-04", None))[0]
    assert t["kind"] == "not_entered" and t["fixed"] is None and t["variable"] is None
    row = tonnage_table([t])[0]
    assert row["Fixed cost per quintal (₹)"] == f"{NA} (not entered: paddy milled (quintals))"
    assert row["Paddy milled (quintals)"] == "not entered"
    for line in tn.explain_tonnage([t], "en"):
        assert "not available. Not entered: paddy milled (quintals)." in line and "₹" not in line


def test_per_quintal_is_no_longer_in_the_per_bill_explanation():
    r = analyse([run_month("2026-04", 8000)])[0]
    assert not any("quintal" in x for x in explain(r, "en"))


# --- standby months and zero ------------------------------------------------------

def test_standby_month_with_no_tonnage_shows_standby_cost():
    b = lt("2026-07", 5, 300, fixed_chg=5625, energy_chg=2010, duty=18, other_levies=0)
    t = rows_for(b)[0]
    assert t["kind"] == "standby_cost"
    assert (t["standby_fixed"], t["standby_variable"]) == (5625, 2028)
    assert t["fixed"] is None and t["total_per_q"] is None
    row = tonnage_table([t])[0]
    assert row["Fixed cost per quintal (₹)"] == "standby month: see standby cost"
    assert (row["Standby cost: fixed (₹)"], row["Standby cost: variable (₹)"]) == \
        ("5,625.00", "2,028.00")
    assert tn.explain_tonnage([t], "en") == [
        "2026-07: standby month with no paddy milled. Standby cost: fixed ₹5,625.00, variable "
        "₹2,028.00. No per-quintal figure is worked out."]


def test_standby_month_with_zero_tonnage_is_standby_cost_not_a_division():
    b = lt("2026-07", 5, 300, quintals=0, fixed_chg=5625, energy_chg=2010, duty=18,
           other_levies=0)
    t = rows_for(b)[0]
    assert t["kind"] == "standby_cost" and t["standby_fixed"] == 5625


def test_standby_cost_not_available_names_missing_charges():
    t = rows_for(lt("2026-07", 5, 300, fixed_chg=5625))[0]
    assert t["standby_missing"] == ["energy_chg", "duty", "other_levies"]
    row = tonnage_table([t])[0]
    assert row["Standby cost: fixed (₹)"] == "5,625.00"
    assert row["Standby cost: variable (₹)"].startswith(f"{NA} (not entered: energy charge")
    assert "Standby cost: not available." in tn.explain_tonnage([t], "en")[0]


def test_zero_tonnage_in_a_run_month_never_divides():
    t = rows_for(run_month("2026-04", 0))[0]
    assert t["kind"] == "zero_in_run_month" and t["fixed"] is None
    assert "entered as zero" in tn.explain_tonnage([t], "en")[0]
    assert tonnage_table([t])[0]["Fixed cost per quintal (₹)"] == \
        f"{NA} (paddy milled is entered as zero)"


def test_standby_month_with_tonnage_gets_per_quintal_figures():
    b = lt("2026-07", 5, 300, quintals=100, fixed_chg=5625, energy_chg=2010, duty=18,
           other_levies=0)
    assert rows_for(b)[0]["fixed"]["value"] == 56.25


# --- milling charge: typed by the owner, nothing built in --------------------------

def test_no_milling_rate_is_hard_coded():
    assert rows_for(run_month("2026-04", 8000))[0]["pct_of_charge"] is None
    assert inspect.signature(tn.tonnage_rows).parameters["milling_charge"].default is None
    assert not any("mill" in k for k in OWN_INDICATORS if "charge" in k)
    assert "Milling charge" not in " ".join(tonnage_table(rows_for(run_month("2026-04", 8000)))[0])


def test_entered_milling_charge_shown_beside_cost_and_as_a_percentage():
    t = rows_for(run_month("2026-04", 8000), charge=60.0)[0]
    assert t["milling_charge"] == 60.0 and t["pct_of_charge"] == round(17.70 / 60 * 100, 2) == 29.5
    row = tonnage_table([t])[0]
    assert row["Electricity per quintal (₹)"] == "17.70"
    assert row["Milling charge you entered (₹ per quintal)"] == "60.00"
    assert row["Electricity as % of milling charge"] == "29.5%"
    assert tn.explain_tonnage([t], "en")[-1] == (
        "2026-04: electricity per quintal ₹17.70 (fixed plus variable), beside the milling "
        "charge you entered of ₹60.00 per quintal. That is 29.5% of it.")


def test_derived_figures_are_worked_out_from_the_two_decimal_figures_shown():
    # sample April bill: 140,825 / 8,000 = 17.603125. On screen: 0.70 + 16.90 = 17.60,
    # and 17.60 / 60 = 29.33%, not 29.34% from the unrounded figure.
    b = lt("2026-04", 70, 20000, quintals=8000, fixed_chg=5625, energy_chg=134000,
           duty=1200, other_levies=0)
    t = rows_for(b, charge=60.0)[0]
    assert (t["fixed"]["value"], t["variable"]["value"]) == (0.7, 16.9)
    assert t["total_per_q"] == round(0.7 + 16.9, 2) == 17.6
    assert t["pct_of_charge"] == round(17.60 / 60 * 100, 2) == 29.33
    assert round(140825 / 8000 / 60 * 100, 2) == 29.34          # what the old way gave
    # total per quintal is the sum of the two shown figures even when rounding differs
    odd = rows_for(lt("2026-04", 70, 20000, quintals=3, fixed_chg=1, energy_chg=1, duty=0,
                      other_levies=0))[0]
    assert (odd["fixed"]["value"], odd["variable"]["value"], odd["total_per_q"]) == \
        (0.33, 0.33, 0.66)


def test_zero_or_missing_milling_charge_gives_no_percentage():
    assert rows_for(run_month("2026-04", 8000), charge=0)[0]["pct_of_charge"] is None
    t = rows_for(lt("2026-04", 70, 20000, quintals=8000, fixed_chg=5625), charge=60.0)[0]
    assert t["pct_of_charge"] is None                      # variable figure not available


# --- units per quintal, trend and unusual months ----------------------------------

def test_units_per_quintal_is_shown_with_its_working():
    t = rows_for(run_month("2026-04", 8000))[0]
    assert t["units"] == {"available": True, "missing": [], "amount": 20000, "value": 2.5}
    assert tonnage_table([t])[0]["Units billed per quintal"] == "2.50 kWh"
    assert tn.explain_tonnage([t], "en")[2] == (
        "2026-04: units billed per quintal 2.50 kWh (20,000 kWh ÷ 8,000 quintals of paddy "
        "milled).")
    no = rows_for(run_month("2026-04", None))[0]
    assert no["units"] is None
    assert tonnage_table([no])[0]["Units billed per quintal"].startswith(NA)


def series(*quintals, units=20000):
    return rows_for(*[lt(f"2026-{i + 4:02d}", 70, units, quintals=q, fixed_chg=5625,
                         energy_chg=134000, duty=1200, other_levies=800)
                      for i, q in enumerate(quintals)])


def test_trend_has_the_per_quintal_figures_month_by_month():
    tr = tn.trend(series(8000, 4000, None, 2000))
    assert [(p["month"], p["fixed"], p["variable"], p["units"]) for p in tr] == [
        ("2026-04", 0.7, 17.0, 2.5), ("2026-05", 1.41, 34.0, 5.0), ("2026-07", 2.81, 68.0, 10.0)]


def test_nothing_is_flagged_with_fewer_than_6_periods_with_tonnage():
    u = tn.unusual(series(8000, 8000, 8000, 8000, 100))       # 5 periods, one extreme
    assert u == [{"unit": "kWh", "periods": 5, "need": 6, "margin": 0.25, "enough": False,
                  "flags": []}]
    assert tn.explain_unusual(u, "en") == [
        "Units billed per quintal (kWh): unusual months are not flagged. Bill periods with "
        "this figure: 5. At least 6 are needed."]


def test_periods_without_tonnage_do_not_count_towards_the_6():
    u = tn.unusual(series(8000, 8000, 8000, None, None, 8000, 8000, 100))[0]
    assert u["periods"] == 6 and u["enough"] and len(u["flags"]) == 1
    u = tn.unusual(series(8000, 8000, 8000, None, None, 8000, 100))[0]
    assert u["periods"] == 5 and not u["flags"]


def test_flag_is_on_units_per_quintal_and_compares_only_with_the_mills_own_months():
    u = tn.unusual(series(8000, 7500, 8200, 7800, 8100, 1000))[0]
    f = u["flags"]
    assert [x["month"] for x in f] == ["2026-09"] and f[0]["direction"] == "above"
    assert (f[0]["value"], f[0]["others"], f[0]["lo"], f[0]["hi"]) == (20.0, 5, 2.44, 2.67)
    line = tn.explain_unusual([u], "en")[0]
    assert line == ("2026-09: units billed per quintal (20.00 kWh) are above the highest of "
                    "this mill's other 5 months by more than 25% (other months: 2.44 to 2.67 "
                    "kWh). This is our own indicator and compares only with this mill's own "
                    "months.")
    assert "₹" not in line
    assert not re.search(r"typical|industry|average mill|benchmark|norm", line, re.I)


def test_rupee_per_quintal_figures_are_never_flagged():
    # one low-volume month: fixed cost per quintal is 8 times the others,
    # but units per quintal are the same, so nothing is flagged
    bills = [lt(f"2026-{i + 4:02d}", 70, 2.5 * q, quintals=q, fixed_chg=5625,
                energy_chg=16.75 * q, duty=0, other_levies=0)
             for i, q in enumerate([8000, 8000, 8000, 8000, 8000, 1000])]
    t = rows_for(*bills)
    assert t[5]["fixed"]["value"] == 5.63 and t[0]["fixed"]["value"] == 0.7
    u = tn.unusual(t)
    assert u[0]["enough"] and u[0]["flags"] == []
    text_ = " ".join(tn.explain_unusual(u, "en"))
    assert "no month is outside this mill's own range" in text_ and "₹" not in text_
    assert set(tn.unusual(t)[0]) == {"unit", "periods", "need", "margin", "enough", "flags"}


def test_month_within_25_percent_of_its_own_range_is_not_flagged():
    u = tn.unusual(series(8000, 7500, 8200, 7800, 8100, 7000))     # 2.86 vs highest 2.67
    assert u[0]["flags"] == []
    assert tn.explain_unusual(u, "en") == [
        "Units billed per quintal (kWh): no month is outside this mill's own range by more "
        "than 25% (6 bill periods compared)."]


def test_low_month_is_flagged_below():
    u = tn.unusual(series(1000, 1100, 1050, 950, 1020, 8000))[0]
    assert [(x["month"], x["direction"]) for x in u["flags"]] == [("2026-09", "below")]


def test_kwh_and_kvah_months_are_not_compared_with_each_other():
    bills = [run_month(f"2026-{m:02d}", 8000) for m in (4, 5, 6)]
    bills.append(Bill("2026-07", 30, "LT", 75, 70, 20000, "kVAh", quintals=100))
    u = tn.unusual(rows_for(*bills), need=3)
    assert [(x["unit"], x["periods"], x["enough"]) for x in u] == [("kVAh", 1, False),
                                                                    ("kWh", 3, True)]
    assert u[1]["flags"] == []


def test_flag_settings_are_our_own_indicators_and_configurable(monkeypatch):
    assert OWN_INDICATORS["tonnage_min_periods"]["value"] == 6
    assert OWN_INDICATORS["tonnage_range_margin"]["value"] == 0.25
    for k in ("tonnage_min_periods", "tonnage_range_margin"):
        assert "not from the tariff" in OWN_INDICATORS[k]["source"]
    t = series(8000, 8000, 8000, 8000, 100)
    assert tn.unusual(t, need=5)[0]["flags"]
    monkeypatch.setitem(OWN_INDICATORS["tonnage_min_periods"], "value", 5)
    assert tn.unusual(t)[0]["enough"]
    assert tn.unusual(series(8000, 7500, 8200, 7800, 8100, 7000), margin=0.05)[0]["flags"]


# --- session only ---------------------------------------------------------------------

def test_tonnage_is_blanked_from_anything_written_to_disk():
    e = en.make_entry(dict(month="2026-04", days="30", conn="LT", contracted="75",
                           recorded="70", units="20000", billing_unit="kWh",
                           quintals="8000", fixed_chg="5625"), "typed")
    assert en.SESSION_ONLY_FIELDS == ["quintals"]
    s = en.storable(e)
    assert s["values"]["quintals"] == "" and s["sources"]["quintals"] is None
    assert s["values"]["fixed_chg"] == "5625" and s["sources"]["units"] == "typed"
    assert e["values"]["quintals"] == "8000"               # the session copy is untouched


def test_tonnage_is_left_out_of_the_summary_unless_the_box_is_ticked():
    t = rows_for(run_month("2026-04", 8000))
    assert tn.for_summary(t, include=False) == []
    assert tn.for_summary(t, include=None) == [] and tn.for_summary(t, include="yes") == []
    assert tn.for_summary(t, include=True) == t


def test_privacy_note_is_in_telugu_and_english():
    assert "browser session only" in tn.PRIVACY_NOTE["en"]
    assert "not written to disk" in tn.PRIVACY_NOTE["en"]
    assert "unless you tick the box" in tn.PRIVACY_NOTE["en"]
    assert "సెషన్‌లో మాత్రమే" in tn.PRIVACY_NOTE["te"] and "డిస్క్‌లో" in tn.PRIVACY_NOTE["te"]


# --- languages ---------------------------------------------------------------------------

def test_telugu_and_english_tonnage_text_show_identical_numbers():
    bills = [run_month("2026-04", 8000), run_month("2026-05", None), run_month("2026-06", 0),
             lt("2026-07", 5, 300, fixed_chg=5625, energy_chg=2010, duty=18, other_levies=0),
             lt("2026-08", 5, 300), lt("2026-09", 70, 20000, quintals=500, fixed_chg=5625)]
    t = rows_for(*bills, charge=60.0)
    e, te = tn.explain_tonnage(t, "en"), tn.explain_tonnage(t, "te")
    assert len(e) == len(te) and [numbers(x) for x in e] == [numbers(x) for x in te]
    for s in (series(8000, 7500, 8200, 7800, 8100, 1000), series(8000, 100),
              series(8000, 7500, 8200, 7800, 8100, 7000)):
        u = tn.unusual(s)
        e, te = tn.explain_unusual(u, "en"), tn.explain_unusual(u, "te")
        assert len(e) == len(te) and [numbers(x) for x in e] == [numbers(x) for x in te]
