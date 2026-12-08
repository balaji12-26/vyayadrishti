"""Step 6: recomputed charges beside the printed ones."""
import re

import pytest

import entry as en
import recompute as rcm
from display import MISMATCH_TARIFF, NA, OUTSIDE_YEAR, recompute_table
from engine import TARIFF_YEAR, Bill, bills_from_records, tariff_display


def lt(recorded, units, month="2026-07", **kw):
    return Bill(month=month, days=30, conn="LT", contracted=75, recorded=recorded,
                units=units, billing_unit="kWh", **kw)


def ht(recorded, units, month="2026-07", **kw):
    return Bill(month=month, days=30, conn="HT11", contracted=150, recorded=recorded,
                units=units, billing_unit="kVAh", **kw)


def numbers(text):
    return re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", text)


# --- the mode the bill was actually billed in ---------------------------------

def test_normal_rules_when_not_declared_off():
    rc = rcm.recompute(lt(5, 300))
    assert rc["mode"] == "normal"
    assert (rc["billing_demand"], rc["demand_rate"], rc["fixed_calc"]) == (75, 75.0, 5625.0)
    assert (rc["energy_units"], rc["energy_rate"], rc["energy_calc"]) == (300, 6.70, 2010.0)


def test_off_season_rules_when_declared_off():
    rc = rcm.recompute(lt(5, 300, declared_off=True))
    assert rc["mode"] == "off"
    assert (rc["billing_demand"], rc["fixed_calc"]) == (22.5, 1687.5)
    assert (rc["energy_rate"], rc["energy_calc"]) == (7.45, 2235.0)
    row = recompute_table([rc])[0]
    assert row["Recomputed under"] == "off-season rules (bill marked declared off-season)"


def test_ht_declared_off_uses_off_season_floor_and_rate_without_minimum_energy():
    rc = rcm.recompute(ht(10, 500, declared_off=True))
    assert (rc["billing_demand"], rc["fixed_calc"]) == (45, 21375.0)
    assert (rc["energy_units"], rc["energy_calc"], rc["min_energy_applied"]) == (500, 3825.0, False)


# --- the working ---------------------------------------------------------------

def test_working_shows_billing_demand_times_rate_and_units_times_rate():
    rc = rcm.recompute(lt(5, 300, fixed_chg=5625, energy_chg=2010))
    en_ = rcm.explain_recompute(rc, "en")
    assert en_[0] == ("Fixed charge by our reading, normal rules: billing demand 75 × ₹75.00 "
                      "= ₹5,625.00. Printed on the bill: ₹5,625.00. This matches.")
    assert en_[1] == ("Energy charge by our reading, normal rules: 300 kWh × ₹6.70 = ₹2,010.00. "
                      "Printed on the bill: ₹2,010.00. This matches.")
    row = recompute_table([rc])[0]
    assert row["Fixed: billing demand × rate"] == "75 × 75.00"
    assert row["Energy: units × rate"] == "300 kWh × 6.70"
    assert (row["Fixed by our reading (₹)"], row["Fixed printed (₹)"]) == ("5,625.00", "5,625.00")


def test_working_shows_ht_minimum_energy():
    rc = rcm.recompute(ht(10, 500))
    assert rc["min_energy_applied"] and rc["energy_units"] == 6000 and rc["energy_calc"] == 37800.0
    line = rcm.explain_recompute(rc, "en")[1]
    assert "minimum 6,000 kVAh (billed: 500 kVAh) × ₹6.30 = ₹37,800.00" in line
    assert recompute_table([rc])[0]["Energy: units × rate"] == \
        "minimum 6,000 kVAh × 6.30 (billed: 500 kVAh)"


def test_working_shows_ht_demand_above_contracted():
    rc = rcm.recompute(ht(160, 50000))
    assert (rc["excess_demand"], rc["excess_rate"], rc["fixed_calc"]) == (10, 475.0, 80750.0)
    assert ("billing demand 160 × ₹475.00 + demand above contracted 10 × ₹475.00 = ₹80,750.00"
            in rcm.explain_recompute(rc, "en")[0])


# --- match, mismatch, not available ---------------------------------------------

def test_match_means_within_one_rupee():
    assert rcm.recompute(lt(5, 300, fixed_chg=5626, energy_chg=2009.2))["fixed"]["ok"]
    rc = rcm.recompute(lt(5, 300, fixed_chg=5626.01, energy_chg=2009.2))
    assert not rc["fixed"]["ok"] and rc["energy"]["ok"]


def test_mismatch_shows_both_figures_the_difference_and_the_label():
    rc = rcm.recompute(lt(5, 300, fixed_chg=5625, energy_chg=2310))
    e = rc["energy"]
    assert (e["printed"], e["calc"], e["diff"], e["ok"]) == (2310, 2010.0, 300.0, False)
    line = rcm.explain_recompute(rc, "en")[1]
    assert "= ₹2,010.00." in line and "Printed on the bill: ₹2,310.00." in line
    assert "This does not match our reading of the tariff. Difference: ₹300.00." in line
    row = recompute_table([rc])[0]
    assert row["Energy charge"] == MISMATCH_TARIFF == "does not match our reading of the tariff"
    assert (row["Energy by our reading (₹)"], row["Energy printed (₹)"],
            row["Energy difference (₹)"]) == ("2,010.00", "2,310.00", "300.00")
    assert row["Fixed charge"] == "matches"


def test_difference_keeps_its_sign_when_printed_is_lower():
    rc = rcm.recompute(lt(5, 300, fixed_chg=5000, energy_chg=2010))
    assert rc["fixed"]["diff"] == -625.0
    assert "Difference: ₹-625.00." in rcm.explain_recompute(rc, "en")[0]


def test_mismatch_lists_what_our_reading_leaves_out():
    rc = rcm.recompute(lt(5, 300, fixed_chg=5625, energy_chg=2310))
    last = rcm.explain_recompute(rc, "en")[-1]
    for item in ("time-of-day rates", "customer charge", "the LT rate above 75 kW",
                 "excess-energy multipliers", "any minimum energy in the off-season",
                 "tariff values still marked unverified (16/16)"):
        assert item in last
    assert rc["unverified"] == rc["tariff_values"] == 16


def test_left_out_list_is_not_shown_when_everything_matches_or_is_unavailable():
    ok = rcm.explain_recompute(rcm.recompute(lt(5, 300, fixed_chg=5625, energy_chg=2010)), "en")
    na = rcm.explain_recompute(rcm.recompute(lt(5, 300)), "en")
    assert len(ok) == len(na) == 2 and not any("leaves out" in x for x in ok + na)


def test_a_mismatch_is_never_called_an_error():
    rc = rcm.recompute(lt(5, 300, month="2027-05", fixed_chg=5000, energy_chg=2310, tod_peak=50))
    text = " ".join(rcm.explain_recompute(rc, "en")) + " ".join(
        str(v) for v in recompute_table([rc])[0].values())
    assert not re.search(r"error|wrong|overcharg|mistake|incorrect|fault", text, re.I)
    assert "DISCOM" not in text


def test_comparison_not_available_names_the_missing_printed_charge():
    rc = rcm.recompute(lt(5, 300, energy_chg=2010))
    assert rc["fixed"] == {"available": False, "missing": ["fixed_chg"]}
    lines = rcm.explain_recompute(rc, "en")
    assert lines[0].endswith("Comparison with the printed charge: not available. "
                             "Not entered: fixed charge.")
    assert "billing demand 75 × ₹75.00 = ₹5,625.00" in lines[0]     # the working still shows
    assert lines[1].endswith("This matches.")
    row = recompute_table([rc])[0]
    assert row["Fixed charge"] == f"{NA} (not entered: fixed charge)"
    assert row["Fixed printed (₹)"] == NA and row["Fixed difference (₹)"] == NA
    rc2 = rcm.recompute(lt(5, 300, fixed_chg=5625))
    assert recompute_table([rc2])[0]["Energy charge"] == f"{NA} (not entered: energy charge)"
    assert "యూనిట్ ఛార్జీ." in rcm.explain_recompute(rc2, "te")[1]


# --- tariff year ----------------------------------------------------------------

@pytest.mark.parametrize("month,outside", [("2026-03", True), ("2026-04", False),
                                           ("2026-12", False), ("2027-03", False),
                                           ("2027-04", True), ("2025-07", True)])
def test_tariff_year_is_april_2026_to_march_2027(month, outside):
    assert TARIFF_YEAR == {"label": "FY 2026-27", "first_month": "2026-04",
                           "last_month": "2027-03"}
    assert rcm.recompute(lt(5, 300, month=month))["outside_tariff_year"] is outside


def test_bill_outside_tariff_year_is_still_computed_and_labelled():
    rc = rcm.recompute(lt(5, 300, month="2027-05", fixed_chg=5625, energy_chg=2010))
    assert rc["fixed_calc"] == 5625.0 and rc["fixed"]["ok"]
    row = recompute_table([rc])[0]
    assert row["Tariff year"] == OUTSIDE_YEAR == \
        "outside the tariff year in our config; rates assumed unchanged, not verified"
    assert rcm.explain_recompute(rc, "en")[0] == (
        "2027-05 is outside the tariff year in our config (FY 2026-27); rates assumed "
        "unchanged, not verified.")
    inside = recompute_table([rcm.recompute(lt(5, 300))])[0]
    assert inside["Tariff year"] == "within FY in our config"


def test_unchanged_rates_assumption_is_its_own_config_entry_unverified():
    rows = [r for r in tariff_display() if r["Rule"].startswith("ASSUMPTION")]
    assert len(rows) == 1 and "rates assumed unchanged" in rows[0]["Rule"]
    assert rows[0]["Verified against the order"] == "not yet"
    assert rows[0]["Source page"] == "our assumption, not from the order"


# --- time-of-day units ----------------------------------------------------------

def test_tod_units_are_stored_as_entered_and_never_priced():
    plain = rcm.recompute(lt(70, 20000))
    tod = rcm.recompute(lt(70, 20000, tod_peak=4000, tod_offpeak=6000, tod_normal=10000))
    assert tod["tod"] == {"tod_peak": 4000, "tod_offpeak": 6000, "tod_normal": 10000}
    assert (tod["energy_calc"], tod["fixed_calc"]) == (plain["energy_calc"], plain["fixed_calc"])
    assert plain["tod"] == {}


def test_tod_fields_are_optional_columns_and_form_fields():
    bills, errors = bills_from_records([dict(month="2026-07", days=30, conn="LT", contracted=75,
                                             recorded=70, units=20000, billing_unit="kWh",
                                             tod_peak="4000")])
    assert errors == [] and bills[0].tod_peak == 4000.0 and bills[0].tod_normal is None
    assert {"tod_peak", "tod_offpeak", "tod_normal"} <= set(en.FIELD_ORDER)
    assert "tod_peak" not in en.REQUIRED_FIELDS and "tod_peak" not in en.ZERO_FILL_LINES


def test_tod_note_says_not_modelled_and_energy_mismatch_expected():
    rc = rcm.recompute(lt(70, 20000, fixed_chg=5625, energy_chg=139000, tod_peak=4000,
                          tod_normal=16000))
    lines = rcm.explain_recompute(rc, "en")
    note = [x for x in lines if x.startswith("Time-of-day units are entered")]
    assert note == ["Time-of-day units are entered for this bill (peak 4,000 kWh, normal hours "
                    "16,000 kWh), so time-of-day billing applies. It is not modelled here, so a "
                    "difference in the energy charge is expected."]
    assert "does not match our reading of the tariff" in lines[1] and "leaves out" in lines[-1]
    assert recompute_table([rc])[0]["Time-of-day units entered"].startswith("yes")
    assert recompute_table([rcm.recompute(lt(5, 300))])[0]["Time-of-day units entered"] == "no"


def test_tod_note_appears_even_when_the_energy_charge_matches():
    rc = rcm.recompute(lt(5, 300, fixed_chg=5625, energy_chg=2010, tod_normal=300))
    assert any("time-of-day billing applies" in x for x in rcm.explain_recompute(rc, "en"))


# --- languages ------------------------------------------------------------------

def test_telugu_and_english_recompute_text_show_identical_numbers():
    cases = [lt(5, 300, fixed_chg=5625, energy_chg=2010), lt(5, 300),
             lt(5, 300, declared_off=True, fixed_chg=1687.5, energy_chg=2500),
             lt(70, 20000, month="2027-05", fixed_chg=5000, energy_chg=139000, tod_peak=4000,
                tod_offpeak=6000, tod_normal=10000),
             ht(10, 500, fixed_chg=57000, energy_chg=37800), ht(160, 50000, fixed_chg=1)]
    for b in cases:
        rc = rcm.recompute(b)
        e, t = rcm.explain_recompute(rc, "en"), rcm.explain_recompute(rc, "te")
        assert len(e) == len(t)
        assert [numbers(x) for x in e] == [numbers(x) for x in t]


# --- time-of-day units: sum vs billed units ----------------------------------------

def test_tod_sum_matches_billed_units():
    rc = rcm.recompute(lt(70, 20000, tod_peak=4000, tod_offpeak=6000, tod_normal=10000))
    assert rc["tod_check"] == {"available": True, "missing": [], "sum": 20000,
                               "billed": 20000, "ok": True}
    assert ("Time-of-day units: 4,000 + 6,000 + 10,000 = 20,000 kWh. This matches the 20,000 "
            "kWh billed.") in rcm.explain_recompute(rc, "en")
    assert recompute_table([rc])[0]["Time-of-day units vs billed units"] == \
        "matches (sum 20,000 kWh, billed 20,000 kWh)"


def test_tod_sum_mismatch_is_reported_as_a_fact_with_both_figures():
    rc = rcm.recompute(lt(70, 20000, tod_peak=4000, tod_offpeak=6000, tod_normal=9000))
    assert rc["tod_check"]["ok"] is False and rc["tod_check"]["sum"] == 19000
    line = [x for x in rcm.explain_recompute(rc, "en") if x.startswith("Time-of-day units:")][0]
    assert line == ("Time-of-day units: 4,000 + 6,000 + 9,000 = 19,000 kWh, but the bill shows "
                    "20,000 kWh billed.")
    assert recompute_table([rc])[0]["Time-of-day units vs billed units"] == \
        "does not match (sum 19,000 kWh, billed 20,000 kWh)"
    assert rc["energy_calc"] == 134000.0                    # billed units still used, unchanged


def test_tod_check_not_available_when_only_some_fields_are_filled():
    rc = rcm.recompute(lt(70, 20000, tod_peak=4000))
    assert rc["tod_check"] == {"available": False, "missing": ["tod_offpeak", "tod_normal"]}
    assert ("Time-of-day units check: not available. Not entered: off-peak units, "
            "normal-hours units.") in rcm.explain_recompute(rc, "en")
    assert recompute_table([rc])[0]["Time-of-day units vs billed units"] == \
        f"{NA} (not entered: off-peak units, normal-hours units)"


def test_no_tod_check_when_no_tod_field_is_filled():
    rc = rcm.recompute(lt(70, 20000))
    assert rc["tod_check"] is None
    assert not any("Time-of-day" in x for x in rcm.explain_recompute(rc, "en"))
    assert recompute_table([rc])[0]["Time-of-day units vs billed units"] == \
        "no time-of-day units entered"


def test_tod_check_text_identical_numbers_in_both_languages():
    for kw in (dict(tod_peak=4000, tod_offpeak=6000, tod_normal=10000),
               dict(tod_peak=4000, tod_offpeak=6000, tod_normal=9000), dict(tod_peak=4000)):
        rc = rcm.recompute(lt(70, 20000, **kw))
        e, t = rcm.explain_recompute(rc, "en"), rcm.explain_recompute(rc, "te")
        assert len(e) == len(t) and [numbers(x) for x in e] == [numbers(x) for x in t]
