import re

import pytest

from display import NA, checks_table, seasonal_table
from engine import (CHARGE_LINES, SEASON_RULES, TARIFF, Bill, BillError, analyse, bill_split,
                    bills_from_records, check_billing_qty, check_total, check_units, explain,
                    power_factor, short_run, structure_cost, tariff_table)


def lt(recorded, units, **kw):
    kw.setdefault("billing_unit", "kWh")
    return Bill(month="2026-07", days=30, conn="LT", contracted=75,
                recorded=recorded, units=units, **kw)


def ht(recorded, units, **kw):
    kw.setdefault("billing_unit", "kVAh")
    return Bill(month="2026-07", days=30, conn="HT11", contracted=150,
                recorded=recorded, units=units, **kw)


ZERO = dict.fromkeys(CHARGE_LINES, 0)   # every charge line entered as 0


def full(**kw):
    """Charge lines and total all entered (0 unless given)."""
    return dict(ZERO, total=0, **kw) if "total" not in kw else dict(ZERO, **kw)


def rec(**kw):
    base = dict(month="2026-07", days=30, conn="LT", contracted=75, recorded=5,
                units=300, billing_unit="kWh")
    base.update(kw)
    return base


def numbers(text):
    # a number never ends in a comma ("was 70, above" is 70)
    return re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", text)


# --- tariff rules -----------------------------------------------------------

def test_lt_idle_month_both_ways():
    assert structure_cost(lt(5, 0), False)["demand"] == 5625.0
    assert structure_cost(lt(5, 0), True)["demand"] == 1687.5


def test_lt_fixed_charge_on_recorded_when_above_contracted():
    assert structure_cost(lt(80, 1000), False)["demand"] == 80 * 75


def test_lt_energy_rates_normal_and_off():
    assert structure_cost(lt(5, 1000), False)["energy"] == 6700.0
    assert structure_cost(lt(5, 1000), True)["energy"] == 7450.0


def test_lt_break_even_at_5250_units():
    b = lt(5, 5250)
    assert structure_cost(b, False)["total"] == structure_cost(b, True)["total"]


def test_lt_one_day_run_resets_fixed_charge():
    assert structure_cost(lt(70, 850), True)["total"] == 11582.5


def test_ht_floors_and_minimum_energy():
    n = structure_cost(ht(10, 0), False)
    assert n["billing_demand"] == 120 and n["demand"] == 57000.0
    assert n["energy"] == 6000 * 6.30
    assert structure_cost(ht(10, 500), True)["total"] == 25200.0


def test_ht_no_minimum_energy_in_off_season_while_flag_is_off():
    o = structure_cost(ht(10, 0), True)
    assert o["billing_demand"] == 45 and o["energy"] == 0.0


def test_ht_excess_demand_charged_double():
    assert structure_cost(ht(160, 50000), False)["demand"] == 160 * 475 + 10 * 475


def test_lt_above_75kw_refused():
    with pytest.raises(ValueError, match="75 kW"):
        structure_cost(Bill("2026-07", 30, "LT", 100, 50, 1000, "kWh"), False)


# --- item 7: every tariff value has a source page and a verified flag --------

def test_every_tariff_value_has_page_and_verified_flag():
    rows = tariff_table()
    assert len(rows) == sum(len(v) for v in TARIFF.values()) + len(SEASON_RULES)
    for r in rows:
        assert isinstance(r["value"], float)
        assert "page" in r and (r["page"] is None or r["page"].startswith("p"))
        assert isinstance(r["verified"], bool)


# --- billing unit -----------------------------------------------------------

def test_billing_unit_is_required():
    with pytest.raises(BillError, match="Billing unit is missing"):
        structure_cost(Bill("2026-07", 30, "LT", 75, 5, 300), False)


def test_unknown_billing_unit_refused():
    with pytest.raises(BillError, match="not recognised"):
        structure_cost(lt(5, 300, billing_unit="units"), False)


def test_ht_must_be_billed_in_kvah():
    with pytest.raises(BillError, match="must be billed in kVAh"):
        structure_cost(ht(10, 500, billing_unit="kWh"), False)


def test_lt_accepts_either_unit_as_printed():
    assert structure_cost(lt(5, 300, billing_unit="kVAh"), False)["billing_unit"] == "kVAh"
    assert structure_cost(lt(5, 300), False)["billing_unit"] == "kWh"


def test_kvah_field_must_equal_units_when_billed_in_kvah():
    assert check_billing_qty(ht(10, 500, kvah=500))["ok"]
    bad = ht(10, 500, kvah=620)
    assert check_billing_qty(bad) == {"field": 620, "billed": 500, "ok": False}
    r = analyse([bad])[0]
    assert r["qty_ok"] is False and r["units_billed"] == 500   # units not replaced
    assert any("620" in line and "500" in line for line in explain(r, "en"))


def test_no_quantity_check_when_separate_field_is_empty():
    assert check_billing_qty(ht(10, 500)) is None
    assert check_billing_qty(lt(5, 300, kvah=320)) is None   # billed in kWh, kwh empty
    assert analyse([ht(10, 500)])[0]["qty_ok"] is None


def test_billing_unit_shown_beside_every_energy_figure():
    r = analyse([ht(10, 500, prev_reading=0, pres_reading=900, mf=1, **full())])[0]
    for lang in ("en", "te"):
        lines = explain(r, lang)
        assert "500 kVAh" in lines[0]                      # bill split
        assert "900 kVAh" in lines[1] and "500 kVAh" in lines[1]   # reading check
        assert "500 kVAh" in lines[3]                      # seasonal comparison


# --- bill checks ------------------------------------------------------------

def test_units_check_uses_multiplying_factor():
    assert check_units(lt(5, 300, prev_reading=100, pres_reading=130, mf=10))["ok"]
    bad = check_units(lt(5, 300, prev_reading=100, pres_reading=130, mf=1))
    assert bad["available"] and not bad["ok"] and bad["calc"] == 30


def test_total_gap_is_reported_not_hidden():
    b = lt(5, 300, **full(fixed_chg=5625, energy_chg=2010, duty=18, total=8653))
    t = check_total(b)
    assert t["sum"] == 7653.0 and t["gap"] == 1000.0 and not t["ok"]


def test_total_check_matches_within_rounding():
    b = lt(5, 300, **full(fixed_chg=5625, energy_chg=2010.4, duty=18, total=7653))
    assert check_total(b)["ok"] and check_total(b)["gap"] == -0.4


def test_pf_only_when_kwh_and_kvah_are_both_entered():
    assert power_factor(lt(5, 300, kwh=300, kvah=320))["pf"] == 0.938
    p = power_factor(lt(5, 300, kwh=300))
    assert not p["available"] and p["missing"] == ["kvah"]
    assert power_factor(lt(5, 300))["missing"] == ["kwh", "kvah"]
    r = analyse([lt(5, 300, kwh=300)])[0]
    assert r["pf"] is None
    assert "Power factor: not available. Not entered: kVAh consumed." in explain(r, "en")


def test_pf_not_available_when_kvah_is_zero():
    p = power_factor(lt(5, 0, kwh=0, kvah=0))
    assert not p["available"] and p["missing"] == [] and p["zero"] == "kvah"
    r = analyse([lt(5, 0, kwh=0, kvah=0)])[0]
    assert "Power factor: not available, because kVAh consumed is zero." in explain(r, "en")


def test_short_run_flag():
    assert short_run(lt(70, 850)) and not short_run(lt(70, 20000)) and not short_run(lt(5, 300))


# --- item 4: break-even month has its own sentence ---------------------------

def test_break_even_month_is_not_called_higher():
    r = analyse([lt(5, 5250)])[0]
    assert r["diff"] == 0
    en, te = explain(r, "en"), explain(r, "te")
    assert any("would be the same" in line for line in en)
    assert not any("higher" in line or "lower" in line for line in en)
    assert not any("ఎక్కువగా" in line or "తక్కువగా" in line for line in te)


# --- items 5 and 6: rupee amounts carry two decimals, text matches table -----

def test_rupee_amounts_in_text_have_two_decimals_and_match_table():
    r = analyse([lt(5, 300, quintals=7,
                    **full(fixed_chg=5625, energy_chg=2010, duty=18, total=8653))])[0]
    assert r["diff"] == 3712.5
    table = seasonal_table([r])[0]
    for lang in ("en", "te"):
        text = " ".join(explain(r, lang))
        assert "₹3,712.50" in text                  # not rounded down to 3,712
        assert "₹" + table["Difference (₹)"] in text
        assert "₹" + checks_table([r])[0]["Unexplained amount (₹)"] in text
        assert all(re.fullmatch(r"-?[\d,]+\.\d\d", a) for a in re.findall(r"₹(-?[\d,.]*\d)", text))


def test_telugu_and_english_show_identical_numbers():
    cases = [lt(70, 20000, quintals=8000, **full(fixed_chg=5625, energy_chg=134000)),
             lt(5, 5250), lt(70, 850, prev_reading=0, pres_reading=900, mf=1),
             lt(5, 300, kwh=300, kvah=320, **full(total=1000)),
             lt(5, 0, kwh=0, kvah=0, quintals=0, **full()),
             ht(10, 500, kvah=620), ht(160, 50000)]
    for r in analyse(cases):
        en, te = explain(r, "en"), explain(r, "te")
        assert len(en) == len(te)
        assert [numbers(x) for x in en] == [numbers(x) for x in te]


# --- item 8: bad rows give a clear message, not a crash ----------------------

def test_good_rows_load():
    bills, errors = bills_from_records([rec(declared_off="False", quintals=float("nan"))])
    assert errors == [] and bills[0].declared_off is False and bills[0].quintals is None


def test_unknown_column_is_named():
    bills, errors = bills_from_records([rec(surcharge=5)])
    assert bills == [] and "Row 1 (2026-07)" in errors[0] and "surcharge" in errors[0]


def test_lt_above_75kw_row_gives_message_not_exception():
    bills, errors = bills_from_records([rec(), rec(month="2026-08", contracted=100)])
    assert len(bills) == 1 and len(errors) == 1
    assert "Row 2 (2026-08)" in errors[0] and "not supported yet" in errors[0]


def test_missing_required_value_is_not_guessed():
    bills, errors = bills_from_records([rec(billing_unit=None), rec(units=float("nan"))])
    assert bills == []
    assert "billing_unit" in errors[0] and "units" in errors[1]


def test_non_numeric_value_is_named():
    _, errors = bills_from_records([rec(units="three hundred")])
    assert "'units' must be a number" in errors[0]


def test_ht_row_in_kwh_is_refused_with_reason():
    _, errors = bills_from_records([rec(conn="HT11", contracted=150, billing_unit="kWh")])
    assert "must be billed in kVAh" in errors[0]


def test_fully_empty_rows_are_skipped():
    empty = {k: None for k in rec()}
    assert bills_from_records([empty, rec()]) == (bills_from_records([rec()])[0], [])


# --- blank fields: "not available", naming the missing field, never a default -

def test_total_check_not_available_names_missing_charge_lines():
    b = lt(5, 300, fixed_chg=5625, energy_chg=2010, duty=18, total=7653)
    t = check_total(b)
    assert not t["available"] and "gap" not in t
    assert t["missing"] == ["other_levies", "arrears", "late_fee", "adjustments"]
    r = analyse([b])[0]
    assert r["total_ok"] is None and r["total_gap"] is None
    assert ("Bill total check: not available. Not entered: other levies, arrears, late fee, "
            "adjustments.") in explain(r, "en")
    assert checks_table([r])[0]["Unexplained amount (₹)"] == NA


def test_total_check_not_available_when_total_not_entered():
    t = check_total(lt(5, 300, **ZERO))
    assert not t["available"] and t["missing"] == ["total"]


def test_blank_charge_line_is_not_treated_as_zero():
    with_zero = lt(5, 300, **full(fixed_chg=5625, energy_chg=2010, duty=18, total=7653))
    blank = lt(5, 300, fixed_chg=5625, energy_chg=2010, duty=18, total=7653,
               other_levies=0, late_fee=0, adjustments=0)        # arrears left blank
    assert check_total(with_zero)["ok"]
    assert check_total(blank) == {"available": False, "missing": ["arrears"], "zero": None}


def test_reading_check_not_available_without_mf_and_mf_is_never_assumed_to_be_1():
    b = lt(5, 300, prev_reading=150000, pres_reading=150300)   # would match if mf were 1
    u = check_units(b)
    assert b.mf is None and not u["available"] and u["missing"] == ["mf"]
    r = analyse([b])[0]
    assert r["units_ok"] is None and r["units_calc"] is None
    assert ("Meter reading check: not available. Not entered: multiplying factor."
            in explain(r, "en"))
    assert check_units(lt(5, 300, prev_reading=150000, pres_reading=150300, mf=1))["ok"]


def test_reading_check_names_each_missing_reading():
    assert check_units(lt(5, 300, mf=1))["missing"] == ["prev_reading", "pres_reading"]
    assert check_units(lt(5, 300, pres_reading=10, mf=1))["missing"] == ["prev_reading"]


def test_bill_split_not_available_names_missing_fields():
    b = lt(5, 300, **dict(ZERO, energy_chg=None))
    s = bill_split(b)
    assert not s["available"] and s["missing"] == ["energy_chg", "total"]
    r = analyse([b])[0]
    assert r["fixed"] is None and r["energy"] is None and r["levies"] is None
    assert explain(r, "en")[0] == "Bill split: not available. Not entered: energy charge, bill total."
    assert explain(r, "te")[0].startswith("బిల్లు విభజన: అందుబాటులో లేదు.")


def test_seasonal_comparison_runs_with_every_optional_field_blank():
    r = analyse([Bill("2026-07", 31, "LT", 75, 5, 300, "kWh")])[0]
    assert (r["normal"], r["off"], r["diff"]) == (7635.0, 3922.5, 3712.5)
    assert all(r["missing"][k] for k in ("split", "units", "total", "pf"))
    en = explain(r, "en")
    assert sum("not available" in line for line in en) == 4
    assert any("₹3,712.50 lower" in line for line in en)
    row = seasonal_table([r])[0]
    assert row["Difference (₹)"] == "3,712.50" and row["Off-season billing would be"] == "lower"


def test_no_figure_appears_for_an_unavailable_check():
    r = analyse([Bill("2026-07", 31, "LT", 75, 5, 300, "kWh")])[0]
    for lang in ("en", "te"):
        na_lines = [x for x in explain(r, lang) if "₹" not in x]
        assert len(na_lines) == 4 and not any(numbers(x) for x in na_lines)


# --- step 3: the three checks on each bill -----------------------------------

def test_reading_check_sentence_shows_the_working():
    r = analyse([lt(5, 300, prev_reading=150000, pres_reading=150030, mf=10)])[0]
    line = explain(r, "en")[1]
    assert line == ("Meter readings: (150,030 − 150,000) × 10 = 300 kWh. "
                    "This matches the 300 kWh billed.")
    bad = explain(analyse([lt(5, 300, prev_reading=150000, pres_reading=150030, mf=1)])[0], "en")[1]
    assert "= 30 kWh, but the bill shows 300 kWh" in bad


def test_total_check_sentence_shows_sum_total_and_gap():
    ok = analyse([lt(5, 300, **full(fixed_chg=5625, energy_chg=2010, duty=18, total=7653))])[0]
    assert ("The printed charges add up to ₹7,653.00. This matches the printed total of "
            "₹7,653.00.") in explain(ok, "en")
    bad = analyse([lt(5, 300, **full(fixed_chg=5625, energy_chg=2010, duty=18, total=8653))])[0]
    assert ("The printed charges add up to ₹7,653.00, but the printed total is ₹8,653.00. "
            "Unexplained amount: ₹1,000.00.") in explain(bad, "en")


def test_checks_table_has_one_row_per_bill_with_three_checks():
    rows = analyse([
        lt(5, 300, prev_reading=0, pres_reading=300, mf=1, kwh=300, kvah=320,
           **full(fixed_chg=5625, energy_chg=2010, duty=18, total=7653)),
        lt(5, 300, prev_reading=0, pres_reading=250, mf=1,
           **full(fixed_chg=5625, energy_chg=2010, duty=18, total=8653)),
        lt(5, 300)])
    a, b, c = checks_table(rows)
    assert a["Meter reading × MF vs billed units"] == "matches"
    assert a["Charge lines vs printed total"] == "matches"
    assert a["Power factor (kWh ÷ kVAh)"] == "0.938"
    assert b["Meter reading × MF vs billed units"] == "does not match"
    assert (b["From readings"], b["Billed"]) == ("250 kWh", "300 kWh")
    assert b["Charge lines vs printed total"] == "does not match"
    assert (b["Sum of charge lines (₹)"], b["Printed total (₹)"],
            b["Unexplained amount (₹)"]) == ("7,653.00", "8,653.00", "1,000.00")
    assert c["Meter reading × MF vs billed units"].startswith(f"{NA} (not entered: previous")
    assert "multiplying factor" in c["Meter reading × MF vs billed units"]
    assert c["Power factor (kWh ÷ kVAh)"] == f"{NA} (not entered: kWh consumed, kVAh consumed)"


def test_mismatch_wording_never_calls_it_an_error():
    r = analyse([lt(5, 300, prev_reading=0, pres_reading=250, mf=1,
                    **full(fixed_chg=5625, energy_chg=2010, duty=18, total=8653))])[0]
    text = " ".join(explain(r, "en")) + " ".join(map(str, checks_table([r])[0].values()))
    assert not re.search(r"error|wrong|overcharg|mistake", text, re.I)


@pytest.mark.parametrize("month", ["July 2026", "2026-13", "2026-7", "07-2026", "2026-00"])
def test_month_must_be_yyyy_mm(month):
    _, errors = bills_from_records([rec(month=month)])
    assert "not in the form YYYY-MM" in errors[0]



# --- figures derived from displayed figures; hand-style rounding ---------------------

def test_two_decimal_rounding_sends_halves_up_like_a_hand_calculation():
    from engine import r2
    assert (r2(5.625), r2(2.675), r2(0.1 + 0.2), r2(3712.5)) == (5.63, 2.68, 0.3, 3712.5)


def test_structure_total_is_the_sum_of_the_two_displayed_figures():
    b = lt(22.333, 100.333)
    for off in (False, True):
        c = structure_cost(b, off)
        assert c["total"] == round(c["demand"] + c["energy"], 2)
    o = structure_cost(lt(22.555, 0), True)
    assert o["demand"] == 1691.63                    # 22.555 x 75 = 1691.625, halves go up


def test_total_gap_is_printed_total_minus_displayed_sum():
    b = lt(5, 300, **full(fixed_chg=5625.004, energy_chg=2010.004, duty=18.004, total=7654.5))
    t = check_total(b)
    assert t["sum"] == 7653.01 and t["gap"] == round(7654.5 - 7653.01, 2) == 1.49
    assert not t["ok"]
