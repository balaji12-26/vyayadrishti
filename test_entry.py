import pytest

import entry as en
from engine import BillError, tariff_display, tariff_table

GOOD = dict(month="2026-07", days="30", conn="LT", contracted="75", recorded="5",
            units="300", billing_unit="kWh")


def test_every_field_carries_its_source():
    e = en.make_entry(GOOD, "CSV")
    assert set(e["values"]) == set(e["sources"]) == set(en.FIELD_ORDER)
    for k in en.FIELD_ORDER:
        assert e["sources"][k] == ("CSV" if k in GOOD else None)


@pytest.mark.parametrize("source", ["typed", "CSV", "extracted"])
def test_three_sources_are_supported_and_shown(source):
    rows = en.review_rows(en.make_entry(GOOD, source))
    assert len(rows) == len(en.FIELD_ORDER)
    assert {r["Source"] for r in rows} == {source, en.NOT_ENTERED}


def test_unknown_source_is_refused():
    with pytest.raises(ValueError):
        en.make_entry(GOOD, "guessed")


def test_values_are_kept_as_entered_not_reformatted():
    e = en.make_entry(dict(GOOD, total="7653.00", units=" 300 "), "typed")
    assert e["values"]["total"] == "7653.00" and e["values"]["units"] == "300"


def test_blank_fields_are_shown_as_not_entered_never_defaulted():
    rows = {r["Field"]: r for r in en.review_rows(en.make_entry(GOOD, "typed"))}
    mf = rows[en.FIELD_LABELS["mf"]]
    assert mf["Value"] == "" and mf["Source"] == en.NOT_ENTERED


def test_editing_a_csv_value_marks_it_typed_and_clearing_marks_it_not_entered():
    e = en.make_entry(GOOD, "CSV")
    e2 = en.set_field(e, "units", "350")
    assert e2["values"]["units"] == "350" and e2["sources"]["units"] == "typed"
    assert e2["sources"]["days"] == "CSV" and e["values"]["units"] == "300"
    e3 = en.set_field(e2, "units", None)
    assert e3["values"]["units"] == "" and e3["sources"]["units"] is None
    assert en.set_field(e, "units", "300") is e   # unchanged value keeps its source


def test_csv_with_unknown_column_is_refused_whole():
    entries, errors = en.entries_from_records([GOOD, dict(GOOD, consumer_name="x")], "CSV")
    assert entries == [] and "consumer_name" in errors[0]


def test_empty_rows_are_skipped():
    blank = {k: "" for k in GOOD}
    entries, errors = en.entries_from_records([blank, GOOD], "CSV")
    assert len(entries) == 1 and errors == []


def test_problems_name_missing_and_out_of_scope_values():
    assert en.problems(en.make_entry(GOOD, "typed")) == []
    assert "billing_unit" in en.problems(en.make_entry(dict(GOOD, billing_unit=""), "typed"))[0]
    assert "not supported yet" in en.problems(en.make_entry(dict(GOOD, contracted="100"), "CSV"))[0]
    assert "must be a number" in en.problems(en.make_entry(dict(GOOD, units="1,2x"), "typed"))[0]


def test_no_bills_are_released_without_confirmation():
    entries = [en.make_entry(GOOD, "CSV")]
    assert en.confirmed_bills(entries, None) is None
    assert en.confirmed_bills([], en.fingerprint([])) is None


def test_confirmed_entries_become_bills():
    entries = [en.make_entry(GOOD, "CSV")]
    bills = en.confirmed_bills(entries, en.fingerprint(entries))
    assert len(bills) == 1 and bills[0].units == 300.0 and bills[0].days == 30


def test_any_edit_or_added_bill_withdraws_confirmation():
    entries = [en.make_entry(GOOD, "CSV")]
    ok = en.fingerprint(entries)
    assert en.confirmed_bills([en.set_field(entries[0], "units", "301")], ok) is None
    assert en.confirmed_bills(entries + [en.make_entry(GOOD, "typed")], ok) is None


def test_confirmation_does_not_release_a_bill_with_a_problem():
    entries = [en.make_entry(dict(GOOD, conn="HT11", contracted="150"), "typed")]
    assert en.confirmed_bills(entries, en.fingerprint(entries)) is None


# --- tariff pages from the team's notes --------------------------------------

def test_tariff_pages_match_team_notes():
    page = {(r["conn"], r["key"]): r["page"] for r in tariff_table()}
    assert page[("LT", "floor")] == "pp. 175, 184"
    for k in ("demand_rate_off", "floor_off", "energy_off"):
        assert page[("LT", k)] == "pp. 183-184, clause 1.3.2"
        assert page[("HT11", k)] == "p. 208, clause 4.3.2"
    assert page[("HT11", "floor")] == "pp. 208, 218, clause 6.4"
    assert page[("HT11", "min_units_per_kva")] == "p. 208"
    assert page[("HT11", "excess_multiplier")] == "p. 218, clause 6.6"
    not_recorded = {k for k, v in page.items() if v is None}
    assert not_recorded == {("LT", "max_contracted"), ("LT", "demand_rate"), ("LT", "energy"),
                            ("HT11", "demand_rate"), ("HT11", "energy")}


def test_missing_pages_stay_visible_on_screen():
    shown = tariff_display()
    assert sum(r["Source page"] == "page not recorded" for r in shown) == 5
    for rule in ("one month's notice", "allowed twice a year"):
        row = [r for r in shown if rule in r["Rule"]][0]
        assert row["Source page"] == "p. 184 (LT), pp. 208-209 (HT)"
        assert row["Verified against the order"] == "not yet"
    assert any("duty" in r["Rule"] and r["Source page"] == "p. 175" for r in shown)


# --- blank charge lines: the user's choice, never a default --------------------

def test_zero_button_fills_only_blank_charge_lines_and_marks_them_typed():
    e = en.make_entry(dict(GOOD, fixed_chg="5625", energy_chg="2010", total=""), "CSV")
    assert en.blank_charge_lines(e) == ["duty", "other_levies", "arrears", "late_fee",
                                        "adjustments"]
    assert en.ZERO_FILL_LINES == ["duty", "other_levies", "arrears", "late_fee", "adjustments"]
    z = en.zero_blank_charges(e)
    for k in ("duty", "other_levies", "arrears", "late_fee", "adjustments"):
        assert z["values"][k] == "0" and z["sources"][k] == "typed"
    assert z["values"]["fixed_chg"] == "5625" and z["sources"]["fixed_chg"] == "CSV"
    assert z["values"]["total"] == "" and z["sources"]["total"] is None   # total untouched
    assert z["values"]["mf"] == "" and en.blank_charge_lines(z) == []
    assert e["values"]["duty"] == ""                                      # original unchanged


def test_zero_button_never_fills_a_blank_fixed_or_energy_charge():
    from engine import check_total
    e = en.make_entry(dict(GOOD, energy_chg="2010", total="7635"), "typed")   # fixed blank
    assert "fixed_chg" not in en.blank_charge_lines(e)
    z = en.zero_blank_charges(e)
    assert z["values"]["fixed_chg"] == "" and z["sources"]["fixed_chg"] is None
    assert z["values"]["arrears"] == "0"
    bill = en.confirmed_bills([z], en.fingerprint([z]))[0]
    assert bill.fixed_chg is None
    assert check_total(bill) == {"available": False, "missing": ["fixed_chg"], "zero": None}
    only_core_blank = en.make_entry(dict(GOOD, duty="0", other_levies="0", arrears="0",
                                         late_fee="0", adjustments="0"), "typed")
    assert en.blank_charge_lines(only_core_blank) == []      # so no button is offered


def test_zero_fill_changes_the_fingerprint_so_confirmation_is_needed_again():
    e = en.make_entry(GOOD, "CSV")
    assert en.confirmed_bills([en.zero_blank_charges(e)], en.fingerprint([e])) is None


def test_blank_charge_lines_reach_the_bill_as_none_not_zero():
    e = en.make_entry(GOOD, "typed")
    b = en.confirmed_bills([e], en.fingerprint([e]))[0]
    assert b.arrears is None and b.mf is None and b.total is None


@pytest.mark.parametrize("col", ["consumer_no", "consumer_number", "name", "address"])
def test_csv_with_consumer_identity_columns_is_refused(col):
    entries, errors = en.entries_from_records([dict(GOOD, **{col: "x"})], "CSV")
    assert entries == [] and col in errors[0]

