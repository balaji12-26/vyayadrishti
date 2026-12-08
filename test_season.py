import re

import pytest

import season as sn
from display import plan_table, plan_totals
from engine import Bill, BillError, structure_cost, tariff_display


def lt(month, recorded, units, **kw):
    return Bill(month=month, days=30, conn="LT", contracted=75, recorded=recorded,
                units=units, billing_unit="kWh", **kw)


def ht(month, recorded, units, **kw):
    return Bill(month=month, days=30, conn="HT11", contracted=150, recorded=recorded,
                units=units, billing_unit="kVAh", **kw)


def year(run_months, start_year=2026):
    """12 synthetic LT bills, April to March: runs in run_months, idle otherwise."""
    bills = []
    for i in range(12):
        m = (3 + i) % 12 + 1
        y = start_year + (1 if m < 4 else 0)
        bills.append(lt(f"{y}-{m:02d}", 70, 20000) if m in run_months
                     else lt(f"{y}-{m:02d}", 5, 300))
    return bills


RUN_N, RUN_O = 139625.0, 154250.0     # run month: normal, off-season
IDLE_N, IDLE_O = 7635.0, 3922.5       # idle month: normal, off-season


def numbers(text):
    # a number never ends in a comma ("2026-09, which" is 2026 and 09)
    return re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", text)


# --- choosing a season --------------------------------------------------------

def test_season_is_continuous_block():
    assert sn.season_months(4, 3) == [4, 5, 6]
    assert sn.season_months(1, 12) == list(range(1, 13))


def test_season_may_wrap_around_the_year_end():
    assert sn.season_months(11, 4) == [11, 12, 1, 2]
    assert sn.season_months(12, 3) == [12, 1, 2]


@pytest.mark.parametrize("length", [0, 1, 2])
def test_season_shorter_than_3_months_is_refused(length):
    with pytest.raises(BillError, match="at least 3 continuous months"):
        sn.season_months(4, length)
    with pytest.raises(BillError, match="at least 3 continuous months"):
        sn.season_plan(year({4, 5}), 4, length)


@pytest.mark.parametrize("start,length", [(0, 3), (13, 3), (4, 13), (4, 3.5), ("4", 3)])
def test_impossible_seasons_are_refused(start, length):
    with pytest.raises(BillError):
        sn.season_months(start, length)


def test_minimum_season_length_comes_from_the_tariff_config_with_its_page():
    row = [r for r in tariff_display() if "Shortest season" in r["Rule"]][0]
    assert row["Value"] == "3" and row["Source page"] == "pp. 184, 208-209"
    assert sn.min_season_months() == 3


# --- yearly totals ------------------------------------------------------------

def test_season_months_billed_normal_and_all_others_off_season():
    plan = sn.season_plan(year({4, 5, 6}), 4, 3)
    by = {r["month_no"]: r for r in plan["rows"]}
    assert [m for m, r in by.items() if r["in_season"]] == [4, 5, 6]
    assert all(by[m]["chosen"] == RUN_N for m in (4, 5, 6))
    assert all(by[m]["chosen"] == IDLE_O for m in (7, 8, 9, 10, 11, 12, 1, 2, 3))
    assert plan["total_none"] == 3 * RUN_N + 9 * IDLE_N == 487590.0
    assert plan["total_declared"] == 3 * RUN_N + 9 * IDLE_O == 454177.5
    assert plan["diff"] == 33412.5 and not plan["partial"] and plan["missing"] == []


def test_wrap_around_season_totals():
    bills = year({11, 12, 1, 2})
    plan = sn.season_plan(bills, 11, 4)
    assert sorted(r["month_no"] for r in plan["rows"] if r["in_season"]) == [1, 2, 11, 12]
    assert [r["month"] for r in plan["rows"] if r["in_season"]] == \
        ["2026-11", "2026-12", "2027-01", "2027-02"]
    assert plan["total_declared"] == 4 * RUN_N + 8 * IDLE_O
    assert plan["diff"] == 8 * (IDLE_N - IDLE_O)
    assert "November to February, 4 months" in " ".join(sn.explain_plan(plan, "en"))


def test_totals_are_the_sum_of_the_per_month_engine_figures():
    bills = year({4, 5, 6}) [:7] + [ht("2026-11", 10, 500)]
    plan = sn.season_plan(bills, 4, 3)
    assert plan["total_none"] == round(sum(structure_cost(b, False)["total"] for b in bills), 2)
    assert plan["total_declared"] == round(sum(r["chosen"] for r in plan["rows"]), 2)


def test_partial_year_names_missing_months_and_labels_total_partial():
    bills = [b for b in year({4, 5, 6}) if b.month not in ("2026-08", "2027-01", "2027-02")]
    plan = sn.season_plan(bills, 4, 3)
    assert plan["partial"] and plan["missing"] == [1, 2, 8] and plan["months_loaded"] == 9
    assert plan["total_none"] == 3 * RUN_N + 6 * IDLE_N
    en = sn.explain_plan(plan, "en")
    assert en[0].startswith("PARTIAL YEAR") and "Missing: January, February, August." in en[0]
    assert "లేని నెలలు: జనవరి, ఫిబ్రవరి, ఆగస్టు." in sn.explain_plan(plan, "te")[0]
    assert plan_totals(plan)[0]["Yearly total covers"] == "PARTIAL: 9 of 12 months"
    assert "for the 9 loaded months" in en[1]


def test_full_year_is_not_labelled_partial():
    plan = sn.season_plan(year({4, 5, 6}), 4, 3)
    assert plan_totals(plan)[0]["Yearly total covers"] == "12 months"
    assert not any("PARTIAL" in line for line in sn.explain_plan(plan, "en"))


def test_two_bills_in_one_calendar_month_are_refused():
    with pytest.raises(BillError, match="same calendar month"):
        sn.season_plan([lt("2026-04", 5, 300), lt("2027-04", 5, 300)], 4, 3)


# --- off-season months that come out higher -----------------------------------

def test_break_even_units():
    assert sn.break_even_units(lt("2026-07", 5, 0)) == 5250.0      # 3937.50 / 0.75
    assert sn.break_even_units(lt("2026-08", 70, 0)) == 500.0      # 375.00 / 0.75
    assert sn.break_even_units(lt("2026-08", 80, 0)) == 0.0        # no fixed-charge relief
    be = sn.break_even_units(ht("2026-07", 10, 0))                 # past the HT minimum energy
    b = ht("2026-07", 10, be)
    assert abs(structure_cost(b, True)["total"] - structure_cost(b, False)["total"]) < 0.05


def test_higher_month_marked_with_both_reasons():
    plan = sn.season_plan(year({4, 5, 6})[:4] + [lt("2026-08", 70, 850)], 4, 3)
    r = [x for x in plan["rows"] if x["month"] == "2026-08"][0]
    assert r["off_higher"] and r["higher_by"] == 262.5 and r["reasons"] == ["demand", "units"]
    row = [x for x in plan_table(plan) if x["Month"] == "2026-08"][0]
    assert row["Off-season month that comes out HIGHER"] == "HIGHER by ₹262.50"
    assert "recorded demand 70 is above 30% of contracted (22.5)" in row["Reason"]
    assert "units 850 kWh are above the break-even of 500 kWh" in row["Reason"]
    line = [x for x in sn.explain_plan(plan, "en") if x.startswith("2026-08")][0]
    assert "₹11,582.50" in line and "₹11,320.00" in line and "₹262.50 HIGHER" in line


def test_higher_month_with_low_demand_gives_only_the_units_reason():
    plan = sn.season_plan([lt("2026-04", 70, 20000), lt("2026-07", 20, 6000)], 4, 3)
    r = plan["rows"][1]
    assert r["off_higher"] and r["reasons"] == ["units"] and r["break_even"] == 5250.0


def test_lower_off_season_month_and_season_months_are_not_marked():
    plan = sn.season_plan(year({4, 5, 6}), 4, 3)
    assert not any(r["off_higher"] for r in plan["rows"])
    assert all(x["Off-season month that comes out HIGHER"] == "" for x in plan_table(plan))
    # a run month inside the season is billed normal, so it is not marked either
    assert plan["rows"][0]["in_season"] and plan["rows"][0]["higher_by"] is None


def test_run_month_left_outside_the_season_is_marked_higher():
    plan = sn.season_plan(year({4, 5, 6, 7}), 4, 3)
    july = [r for r in plan["rows"] if r["month"] == "2026-07"][0]
    assert july["off_higher"] and july["higher_by"] == RUN_O - RUN_N == 14625.0


# --- already on seasonal billing ----------------------------------------------

def test_declared_off_bills_reverse_the_comparison():
    bills = year({4, 5, 6})
    for b in bills:
        b.declared_off = b.month not in ("2026-04", "2026-05", "2026-06")
    plan = sn.season_plan(bills, 4, 3)
    assert plan["already_seasonal"] and len(plan["marked_off"]) == 9
    en = sn.explain_plan(plan, "en")
    assert "already appears to be on seasonal billing" in en[0]
    assert en[1].startswith("With the season April to June, 3 months declared")
    assert en[1].index("454,177.50") < en[1].index("487,590.00")     # seasonal total first
    assert en[2] == "That is ₹33,412.50 higher by our reading of the tariff."
    fwd = sn.explain_plan(sn.season_plan(year({4, 5, 6}), 4, 3), "en")
    assert fwd[0].startswith("With no declaration") and "33,412.50 lower" in fwd[1]


def test_chosen_season_that_disagrees_with_the_bills_is_pointed_out():
    bills = year({4, 5, 6})
    bills[3].declared_off = True                     # 2026-07 marked off-season on the bill
    plan = sn.season_plan(bills, 5, 3)               # May-July chosen
    assert plan["season_marked_off"] == ["2026-07"]
    assert "The chosen season includes 2026-07" in sn.explain_plan(plan, "en")[-1]


# --- wording ------------------------------------------------------------------

def test_same_totals_get_their_own_sentence():
    plan = sn.season_plan([lt("2026-04", 5, 5250), lt("2026-07", 5, 5250)], 4, 3)
    assert plan["diff"] == 0
    assert "The two totals are the same" in sn.explain_plan(plan, "en")[-1]


def test_telugu_and_english_plan_text_show_identical_numbers():
    marked = year({4, 5, 6, 7})
    marked[5].declared_off = True
    for bills, start, length in [(year({4, 5, 6}), 4, 3), (year({4, 5, 6, 7})[:9], 4, 3),
                                 (year({11, 12, 1}), 11, 4), (marked, 4, 6)]:
        plan = sn.season_plan(bills, start, length)
        en, te = sn.explain_plan(plan, "en"), sn.explain_plan(plan, "te")
        assert len(en) == len(te)
        assert [numbers(x) for x in en] == [numbers(x) for x in te]


def test_no_season_is_suggested_and_limits_are_stated():
    plan = sn.season_plan(year({4, 5, 6, 7}), 4, 3)
    text = " ".join(sn.explain_plan(plan, "en") + sn.limits("en")
                    + [str(v) for row in plan_table(plan) for v in row.values()])
    assert not re.search(r"\bbest\b|should|recommend(?!ation)|suggest|save|saving", text, re.I)
    assert "not a recommendation" in text
    en = sn.limits("en")
    assert len(en) == len(sn.limits("te")) == 4
    assert "current billing" in en[0]
    assert "one month's notice" in en[1] and "twice a year" in en[1]
    assert "Time-of-day" in en[2] and "minimum energy" in en[2]
    assert "confirmed with the DISCOM" in en[3]
