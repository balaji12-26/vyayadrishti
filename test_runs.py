"""Step 5: standby vs run months, the short-run indicator, and the extra fixed
charge a short run causes under off-season billing."""
import re

import pytest

import runs
import season as sn
from display import NA, groups_table, plan_table
from engine import (OWN_INDICATORS, TARIFF, Bill, analyse, explain, load_factor, month_type,
                    short_run, short_run_threshold, tariff_table)


def lt(month, recorded, units, **kw):
    return Bill(month=month, days=30, conn="LT", contracted=75, recorded=recorded,
                units=units, billing_unit="kWh", **kw)


def ht(month, recorded, units, **kw):
    return Bill(month=month, days=30, conn="HT11", contracted=150, recorded=recorded,
                units=units, billing_unit="kVAh", **kw)


def numbers(text):
    return re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", text)


# --- standby vs run -----------------------------------------------------------

def test_standby_at_or_below_30_percent_of_contracted_otherwise_run():
    assert month_type(lt("2026-07", 0, 0)) == "standby"
    assert month_type(lt("2026-07", 22.5, 300)) == "standby"      # exactly 30% of 75
    assert month_type(lt("2026-07", 22.6, 300)) == "run"
    assert month_type(ht("2026-07", 45, 500)) == "standby"        # exactly 30% of 150
    assert month_type(ht("2026-07", 45.1, 500)) == "run"


def test_standby_level_comes_from_the_tariff_config():
    assert TARIFF["LT"]["floor_off"]["value"] == TARIFF["HT11"]["floor_off"]["value"] == 0.30


# --- short-run indicator: ours, configurable ----------------------------------

def test_short_run_threshold_is_our_own_indicator_not_a_tariff_value():
    ind = OWN_INDICATORS["short_run_load_factor"]
    assert ind["value"] == short_run_threshold() == 0.05
    assert "not from the tariff" in ind["source"] and "page" not in ind
    assert not any("short" in r["what"].lower() and "run" in r["what"].lower()
                   for r in tariff_table())


def test_load_factor():
    assert load_factor(lt("2026-08", 70, 850)) == 850 / (70 * 24 * 30)
    assert load_factor(lt("2026-08", 0, 0)) is None


def test_short_run_needs_demand_above_30_percent_and_low_use():
    assert short_run(lt("2026-08", 70, 850))            # 1.69% of full use
    assert not short_run(lt("2026-08", 70, 20000))      # 39.7%: a normal run month
    assert not short_run(lt("2026-08", 5, 10))          # standby, however low the use
    assert not short_run(lt("2026-08", 22.5, 10))       # exactly at the 30% level


def test_short_run_threshold_is_configurable():
    b = lt("2026-08", 70, 5000)                          # 9.92% of full use
    assert not short_run(b) and short_run(b, lf_limit=0.10) and not short_run(b, lf_limit=0.09)
    assert analyse([b])[0]["short_run"] is False
    r = analyse([b], lf_limit=0.10)[0]
    assert r["short_run"] is True and r["short_run_threshold"] == 0.10
    plan = sn.season_plan([lt("2026-04", 70, 20000), b], 4, 3, lf_limit=0.10)
    assert plan["rows"][1]["short_run"] and not sn.season_plan(
        [lt("2026-04", 70, 20000), b], 4, 3)["rows"][1]["short_run"]


def test_changing_the_config_value_changes_the_default(monkeypatch):
    b = lt("2026-08", 70, 5000)
    monkeypatch.setitem(OWN_INDICATORS["short_run_load_factor"], "value", 0.10)
    assert short_run(b) and analyse([b])[0]["short_run"]


def test_short_run_sentence_says_it_is_our_own_indicator_and_shows_the_threshold():
    r = analyse([lt("2026-08", 70, 850)])[0]
    line = [x for x in explain(r, "en") if x.startswith("Short run")][0]
    assert "our own indicator, not a tariff term" in line
    assert "recorded demand was 70, above the 30% level of 22.5" in line
    assert "only 1.69% of what that demand would give" in line and "threshold is 5%" in line
    assert "fixed charge is set by" not in line          # not true under normal LT billing
    te = [x for x in explain(r, "te") if "మా సొంత సూచిక" in x]
    assert len(te) == 1 and numbers(te[0]) == numbers(line)


# --- yearly totals, standby and run kept apart --------------------------------

FULL = dict(duty=0, other_levies=0, arrears=0, late_fee=0, adjustments=0)


def sample_like():
    return [lt("2026-04", 70, 20000, fixed_chg=5625, energy_chg=134000, total=139625, **FULL),
            lt("2026-07", 5, 300, fixed_chg=5625, energy_chg=2010, total=7635, **FULL),
            lt("2026-08", 70, 850, fixed_chg=5625, energy_chg=5695, total=11320, **FULL),
            lt("2026-09", 5, 300, fixed_chg=5625, energy_chg=2010, total=7635, **FULL)]


def test_standby_and_run_totals_are_separate():
    g = runs.group_totals(analyse(sample_like()))
    s, r = g["standby"], g["run"]
    assert s["months"] == ["2026-07", "2026-09"] and r["months"] == ["2026-04", "2026-08"]
    assert (s["fixed_printed"], s["energy_printed"]) == (11250.0, 4020.0)
    assert (r["fixed_printed"], r["energy_printed"]) == (11250.0, 139695.0)
    assert s["units"] == {"kWh": 600} and r["units"] == {"kWh": 20850}
    assert s["normal_demand"] == 2 * 5625.0 and s["normal_energy"] == 2 * 2010.0
    assert s["fixed_printed"] + r["fixed_printed"] == sum(b.fixed_chg for b in sample_like())


def test_group_totals_label_a_partial_year():
    g = runs.group_totals(analyse(sample_like()))
    assert g["partial"] and g["months_loaded"] == 4 and 5 in g["missing_months"]
    assert all(row["Yearly total covers"] == "PARTIAL: 4 of 12 months"
               for row in groups_table(g))


def test_printed_fixed_total_not_available_names_the_months_without_it():
    bills = sample_like()
    bills[3].fixed_chg = None
    g = runs.group_totals(analyse(bills))
    assert g["standby"]["fixed_printed"] is None and g["standby"]["fixed_missing"] == ["2026-09"]
    assert g["run"]["fixed_printed"] == 11250.0                 # the other group is unaffected
    row = groups_table(g)[0]
    assert row["Printed fixed charges (₹)"] == f"{NA} (fixed charge not entered for: 2026-09)"
    en = runs.explain_groups(g, "en")[0]
    assert "not available. Fixed charge not entered for: 2026-09." in en and "₹" not in en
    assert g["standby"]["normal_demand"] == 11250.0            # our reading needs no printed charge


def test_group_sentences_in_both_languages_with_identical_numbers():
    g = runs.group_totals(analyse(sample_like()))
    en, te = runs.explain_groups(g, "en"), runs.explain_groups(g, "te")
    assert en[0] == ("Standby months: 2 (2026-07, 2026-09). Fixed charges printed on these "
                     "bills add up to ₹11,250.00.")
    assert en[1].startswith("Run months: 2 (2026-04, 2026-08).")
    assert te[0].startswith("స్టాండ్‌బై నెలలు") and te[1].startswith("రన్ నెలలు")
    assert [numbers(x) for x in en] == [numbers(x) for x in te]


def test_empty_group_says_none():
    g = runs.group_totals(analyse([lt("2026-04", 70, 20000)]))
    assert g["standby"]["n"] == 0
    assert runs.explain_groups(g, "en")[0] == "Standby months: none among the loaded bills."
    assert groups_table(g)[0]["Which months"] == "none"


def test_mixed_billing_units_are_not_added_together():
    g = runs.group_totals(analyse([lt("2026-07", 5, 300), ht("2026-08", 10, 500)]))
    assert g["standby"]["units"] == {"kWh": 300, "kVAh": 500}
    assert groups_table(g)[0]["Units billed"] == "300 kWh; 500 kVAh"


# --- extra fixed charge a short run causes under off-season billing -----------

def plan_with(*extra, start=4, length=3):
    return sn.season_plan([lt("2026-04", 70, 20000), lt("2026-07", 5, 300), *extra],
                          start, length)


def test_extra_charge_is_charge_on_recorded_demand_minus_charge_on_30_percent_floor():
    plan = plan_with(lt("2026-08", 70, 850))
    r = plan["rows"][2]
    assert (r["on_recorded"], r["on_floor"], r["extra_fixed"]) == (5250.0, 1687.5, 3562.5)
    assert r["extra_fixed"] == (70 - 0.30 * 75) * 75
    row = plan_table(plan)[2]
    assert row["Extra fixed charge from the run, off-season billing (₹)"] == "3,562.50"
    assert row["Short run (our own indicator)"] == "yes"
    line = [x for x in sn.explain_plan(plan, "en") if "short-run month" in x][0]
    assert line == ("2026-08: short-run month (our own indicator). Billed as off-season, its "
                    "fixed charge is on recorded demand (70) and comes to ₹5,250.00. On the "
                    "30% floor (22.5) it would be ₹1,687.50. The run adds ₹3,562.50.")


def test_ht_extra_demand_charge():
    plan = sn.season_plan([ht("2026-04", 140, 60000), ht("2026-08", 100, 1500)], 4, 3)
    r = plan["rows"][1]
    assert r["short_run"] and r["extra_fixed"] == (100 - 45) * 475 == 26125.0


def test_extra_charge_is_not_shown_for_a_short_run_month_inside_the_season():
    plan = plan_with(lt("2026-06", 70, 850))            # June is in the April-June season
    r = [x for x in plan["rows"] if x["month"] == "2026-06"][0]
    assert r["short_run"] and r["in_season"] and r["extra_fixed"] is None
    assert not any("short-run month" in x for x in sn.explain_plan(plan, "en"))
    row = [x for x in plan_table(plan) if x["Month"] == "2026-06"][0]
    assert row["Extra fixed charge from the run, off-season billing (₹)"] == ""


def test_extra_charge_is_only_in_the_declared_season_view():
    r = analyse([lt("2026-08", 70, 850)])[0]
    assert "extra_fixed" not in r
    assert not any("adds ₹" in x or "floor" in x for x in explain(r, "en"))


def test_standby_and_ordinary_run_months_have_no_extra_charge():
    plan = plan_with(lt("2026-08", 70, 20000))
    assert all(r["extra_fixed"] is None for r in plan["rows"])
    assert plan["short_run_off_months"] == [] and plan["extra_fixed_total"] == 0


def test_one_short_run_month_gets_no_total_sentence():
    plan = plan_with(lt("2026-08", 70, 850))
    assert plan["short_run_off_months"] == ["2026-08"]
    assert not any("add up to" in x for x in sn.explain_plan(plan, "en"))


def test_two_or_more_short_run_months_state_the_total_as_a_fact():
    plan = plan_with(lt("2026-08", 70, 850), lt("2026-10", 60, 700), lt("2026-12", 40, 300))
    assert plan["short_run_off_months"] == ["2026-08", "2026-10", "2026-12"]
    extras = [3562.5, (60 - 22.5) * 75, (40 - 22.5) * 75]
    assert plan["extra_fixed_total"] == sum(extras) == 7687.5
    en = sn.explain_plan(plan, "en")
    total = [x for x in en if "add up to" in x]
    assert total == ["3 off-season months in this plan are short-run months: 2026-08, 2026-10, "
                     "2026-12. The extra fixed charges caused by those runs add up to ₹7,687.50."]
    te = sn.explain_plan(plan, "te")
    assert [numbers(x) for x in en] == [numbers(x) for x in te]


def test_short_run_text_gives_no_advice():
    plan = plan_with(lt("2026-08", 70, 850), lt("2026-10", 60, 700))
    text = " ".join(sn.short_run_lines(plan, "en"))
    assert not re.search(r"combin|merg|should|could|avoid|consider|save|saving|instead of "
                         r"running|recommend|suggest|better", text, re.I)
