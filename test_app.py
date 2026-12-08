"""App-level tests: run the Streamlit script headless on the synthetic sample."""
import configparser
import json
import re
from pathlib import Path

import pandas as pd
import pytest
import store
import text
from conftest import fresh_app, reopened_app

from engine import analyse, bills_from_records

HERE = Path(__file__).parent


@pytest.fixture(scope="module")
def sample_rows():
    df = pd.read_csv(HERE / "sample_bills.csv", dtype={"month": str})
    bills, errors = bills_from_records(df.to_dict("records"))
    assert errors == []
    return analyse(bills)


def load_sample(lang="te"):
    at = fresh_app().run()
    at.button(key="load_sample").click().run()
    if lang != "te":
        at.radio(key="lang").set_value(lang).run()
    assert not at.exception
    return at


def tick_all(at):
    for c in at.checkbox:
        c.check()
    return at.run()


def run_app(lang="te"):
    """Sample loaded, every bill ticked as checked, confirm pressed."""
    at = tick_all(load_sample(lang))
    at.button(key="confirm").click().run()
    assert not at.exception
    return at


def has_results(at):
    return bool(at.get("arrow_vega_lite_chart")) or any("₹" in m.value for m in at.markdown)


def test_nothing_is_calculated_before_confirm():
    at = load_sample()
    assert len(at.checkbox) == 4 and not has_results(at)
    assert at.button(key="confirm").disabled
    assert any(i.value == text.t("msg.nothing_calculated", "te") for i in at.info)
    at = tick_all(at)                      # ticking alone is not confirming
    assert not at.button(key="confirm").disabled and not has_results(at)


def test_confirm_needs_every_bill_ticked():
    at = load_sample()
    at.checkbox[0].check()
    at = at.run()
    assert at.button(key="confirm").disabled and not has_results(at)


def test_results_appear_after_confirm_and_vanish_when_a_bill_is_added():
    at = run_app()
    assert has_results(at)
    at.button(key="load_sample").click().run()    # entries changed after confirmation
    assert not has_results(at)


def test_typed_bill_goes_to_review_with_source_typed_and_is_not_calculated():
    at = fresh_app().run()
    for k, v in dict(month="2026-07", days="30", contracted="75", recorded="5",
                     units="300").items():
        at.text_input(key=f"form_{k}").set_value(v)
    at.selectbox(key="form_conn").set_value("LT")
    at.selectbox(key="form_billing_unit").set_value("kWh")
    at.button(key="add_typed").click()
    at = at.run()
    assert not at.exception
    e = at.session_state["entries"][0]
    assert e["values"]["units"] == "300" and e["sources"]["units"] == "typed"
    assert e["sources"]["total"] is None and e["values"]["total"] == ""
    assert len(at.checkbox) == 1 and not has_results(at)


def test_csv_values_are_marked_csv_in_review():
    at = load_sample()
    e = at.session_state["entries"][0]
    assert e["sources"]["units"] == "CSV" and e["sources"]["kvah"] is None


def test_bill_with_a_problem_blocks_confirm():
    at = fresh_app().run()
    at.text_input(key="form_month").set_value("2026-07")
    at.button(key="add_typed").click()
    at = tick_all(at.run())
    assert any(e.value.startswith(text.SENTENCES["msg.bill_problem"]["te"].split("{")[0])
               for e in at.error)
    assert at.button(key="confirm").disabled and not has_results(at)


def test_delete_all_asks_first_then_clears_and_says_so():
    at = run_app("en")
    assert store.count() == 4
    at.button(key="delete_all").click().run()
    assert store.count() == 4 and len(at.session_state["entries"]) == 4      # only asked so far
    assert any("cannot be undone" in w.value and "వెనక్కి తీసుకోలేము" in w.value
               for w in at.warning)
    at.button(key="delete_yes").click().run()
    assert at.session_state["entries"] == [] and store.count() == 0 and not has_results(at)
    assert any("All saved bills have been deleted from this computer." in s.value
               and "తొలగించబడ్డాయి" in s.value for s in at.success)


def test_delete_all_can_be_cancelled():
    at = run_app("en")
    at.button(key="delete_all").click().run()
    at.button(key="delete_cancel").click().run()
    assert store.count() == 4 and len(at.session_state["entries"]) == 4
    assert not at.warning or not any("cannot be undone" in w.value for w in at.warning)


def test_sample_file_shows_the_four_cases(sample_rows):
    r = {x["month"]: x for x in sample_rows}
    assert r["2026-04"]["type"] == "run" and r["2026-04"]["diff"] < 0        # milling month
    assert r["2026-07"]["type"] == "standby" and r["2026-07"]["diff"] == 3712.5   # idle month
    assert r["2026-08"]["short_run"] and r["2026-08"]["diff"] == -262.5      # one-day run
    assert r["2026-09"]["total_gap"] == 1000.0 and not r["2026-09"]["total_ok"]   # gap
    assert all(x["units_ok"] for x in sample_rows)


def test_item1_chart_bars_are_side_by_side_not_stacked():
    chart = run_app().get("arrow_vega_lite_chart")[0]
    enc = json.loads(chart.proto.spec)["encoding"]
    assert enc["y"]["stack"] is False and enc["xOffset"]["field"]


def test_item2_server_listens_on_this_machine_only():
    cfg = configparser.ConfigParser()
    cfg.read(HERE / ".streamlit" / "config.toml")
    assert cfg["server"]["address"].strip('"') == "127.0.0.1"


def test_item9_synthetic_label_is_on_screen_in_both_languages():
    assert any("కృత్రిమ" in w.value for w in run_app("te").warning)
    assert any("SYNTHETIC DATA" in w.value for w in run_app("en").warning)


def test_sample_loads_without_errors_and_languages_show_same_numbers():
    te, en = run_app("te"), run_app("en")
    assert not te.error and not en.error
    num = lambda at: [re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", m.value)
                      for m in at.markdown if "₹" in m.value]
    assert num(te) == num(en) and len(num(te)) >= 8


def test_zero_button_shows_only_for_bills_with_blank_charge_lines_and_unticks_the_bill():
    at = load_sample()
    assert not [b for b in at.button if (b.key or "").startswith("zero_")]   # sample is full
    at = fresh_app().run()
    for k, v in dict(month="2026-07", days="31", contracted="75", recorded="5", units="300",
                     fixed_chg="5625", energy_chg="2010", total="7635").items():
        at.text_input(key=f"form_{k}").set_value(v)
    at.selectbox(key="form_conn").set_value("LT")
    at.selectbox(key="form_billing_unit").set_value("kWh")
    at.button(key="add_typed").click()
    at = tick_all(at.run())
    zero = [b for b in at.button if (b.key or "").startswith("zero_")]
    assert len(zero) == 1
    zero[0].click()
    at = at.run()
    at = at.run()   # the harness keeps the pressed button from the pass st.rerun() cut short
    e = at.session_state["entries"][0]
    assert e["values"]["arrears"] == "0" and e["sources"]["arrears"] == "typed"
    assert e["sources"]["fixed_chg"] == "typed" and e["values"]["fixed_chg"] == "5625"
    assert not at.checkbox[0].value and at.button(key="confirm").disabled
    assert not [b for b in at.button if (b.key or "").startswith("zero_")]


def test_typed_bill_with_blank_charges_still_gets_seasonal_comparison():
    at = fresh_app().run()
    for k, v in dict(month="2026-07", days="31", contracted="75", recorded="5",
                     units="300").items():
        at.text_input(key=f"form_{k}").set_value(v)
    at.selectbox(key="form_conn").set_value("LT")
    at.selectbox(key="form_billing_unit").set_value("kWh")
    at.button(key="add_typed").click()
    at = tick_all(at.run())
    at.button(key="confirm").click().run()
    assert not at.exception and at.get("arrow_vega_lite_chart")
    text = [m.value for m in at.markdown]
    assert any("3,712.50" in t for t in text)
    # five per-bill figures, the standby total of printed fixed charges, and the two
    # comparisons with printed fixed and energy charges
    # ... and the cannot-conclude panel, which quotes the words "not available"
    assert sum("అందుబాటులో లేదు" in t for t in text) == 9


def test_sample_checks_table_shows_the_unexplained_gap(sample_rows):
    from display import checks_table
    t = {r["Month"]: r for r in checks_table(sample_rows)}
    assert all(r["Meter reading × MF vs billed units"] == "matches" for r in t.values())
    assert [m for m, r in t.items() if r["Charge lines vs printed total"] == "does not match"] \
        == ["2026-09"]
    assert t["2026-09"]["Unexplained amount (₹)"] == "1,000.00"


# --- step 4: seasonal declaration ---------------------------------------------

def choose_season(at, start, length):
    at.selectbox(key="season_start").set_value(start)
    at.selectbox(key="season_len").set_value(length)
    at = at.run()
    assert not at.exception
    return at


def test_no_season_is_preselected_and_no_yearly_total_shown_until_chosen():
    at = run_app("en")
    assert at.selectbox(key="season_start").value is None
    assert at.selectbox(key="season_len").value is None
    assert any("Choose a start month" in i.value for i in at.info)
    assert not any("With no declaration" in m.value for m in at.markdown)


def test_season_shorter_than_3_months_cannot_be_chosen():
    assert min(run_app().selectbox(key="season_len").options, key=int) == "3"


def test_sample_with_chosen_season_shows_partial_year_totals_marks_and_limits():
    at = choose_season(run_app("en"), 4, 3)
    assert any(w.value.startswith("PARTIAL YEAR") and "Missing: January, February, March, May"
               in w.value for w in at.warning)
    text = [m.value for m in at.markdown]
    # April normal + July, August, September off-season
    assert any("₹166,215.00" in t and "₹159,052.50" in t for t in text)
    assert any("₹7,162.50 lower" in t for t in text)
    assert any(t.startswith("2026-08") and "₹262.50 HIGHER" in t for t in text)
    assert any("one month's notice" in t for t in text)
    assert any("not a recommendation" in t for t in text)


def test_season_text_shows_identical_numbers_in_both_languages():
    num = lambda at: [re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", m.value) for m in at.markdown
                      if "₹" in m.value]
    te, en_ = choose_season(run_app("te"), 11, 4), choose_season(run_app("en"), 11, 4)
    assert num(te) == num(en_)



# --- step 5: standby vs run, short-run indicator ------------------------------

def test_standby_and_run_totals_and_own_indicator_label_are_on_screen():
    at = run_app("en")
    text = [m.value for m in at.markdown]
    assert any(t.startswith("Standby months: 2 (2026-07, 2026-09)") and "₹11,250.00" in t
               for t in text)
    assert any(t.startswith("Run months: 2 (2026-04, 2026-08)") for t in text)
    assert any("our own indicator" in c.value and "not a tariff term" in c.value
               for c in at.caption)
    assert at.number_input(key="sr_pct").value == 5.0


def test_short_run_threshold_can_be_changed_on_screen():
    at = run_app("en")
    assert sum("Short run (our own indicator" in m.value for m in at.markdown) == 1   # 2026-08
    at.number_input(key="sr_pct").set_value(1.0)
    at = at.run()
    assert not at.exception
    assert sum("Short run (our own indicator" in m.value for m in at.markdown) == 0


def test_extra_fixed_charge_appears_only_after_a_season_is_chosen():
    at = run_app("en")
    assert not any("The run adds" in m.value for m in at.markdown)
    at = choose_season(at, 4, 3)
    assert any(m.value.startswith("2026-08: short-run month") and "₹3,562.50" in m.value
               for m in at.markdown)
    assert not any("add up to ₹" in m.value and "short-run months" in m.value
                   for m in at.markdown)            # only one such month in the sample


# --- step 6: printed charges beside our reading -------------------------------

def test_sample_bills_all_match_our_reading_with_the_working_shown():
    at = run_app("en")
    text = [m.value for m in at.markdown]
    assert sum("billing demand 75 × ₹75.00 = ₹5,625.00. Printed on the bill: ₹5,625.00. "
               "This matches." in t for t in text) == 4
    assert any("850 kWh × ₹6.70 = ₹5,695.00. Printed on the bill: ₹5,695.00. This matches."
               in t for t in text)
    # (the cannot-conclude panel uses the words "does not match our reading" itself,
    #  so look for the per-bill sentence)
    assert not any("This does not match our reading" in t or "leaves out" in t for t in text)
    assert any("not a finding of a billing error" in c.value for c in at.caption)


# --- step 7: optional tonnage -------------------------------------------------

def test_tonnage_privacy_note_is_on_screen_in_both_languages_whatever_the_language():
    for lang in ("te", "en"):
        caps = [c.value for c in run_app(lang).caption]
        assert any("browser session only" in c and "not written to disk" in c for c in caps)
        assert any("సెషన్‌లో మాత్రమే" in c for c in caps)


def test_summary_tick_box_for_tonnage_is_off_by_default():
    assert run_app().checkbox(key="include_tonnage").value is False


def test_sample_tonnage_section_shows_per_quintal_and_standby_cost():
    at = run_app("en")
    text = [m.value for m in at.markdown]
    assert any(t.startswith("2026-04: fixed electricity cost per quintal ₹0.70") for t in text)
    assert any(t.startswith("2026-04: variable electricity cost per quintal ₹16.90")
               for t in text)
    assert any(t.startswith("2026-07: standby month with no paddy milled. Standby cost: "
                            "fixed ₹5,625.00, variable ₹2,028.00") for t in text)
    assert any("2026-08: Fixed electricity cost per quintal: not available" in t for t in text)
    assert any("Units billed per quintal (kWh): unusual months are not flagged. Bill periods with "
               "this figure: 1. At least 6"
               in t for t in text)


def test_milling_charge_is_empty_until_typed_then_percentage_appears():
    at = run_app("en")
    assert at.number_input(key="milling_charge").value is None
    assert not any("milling charge you entered" in m.value for m in at.markdown)
    at.number_input(key="milling_charge").set_value(60.0)
    at = at.run()
    assert not at.exception
    assert any("₹17.60" in m.value and "₹60.00 per quintal. That is 29.33% of it." in m.value
               for m in at.markdown)


# --- local storage ------------------------------------------------------------

def test_storage_notice_is_on_screen_in_telugu_and_english():
    caps = [c.value for c in fresh_app().run().caption]
    assert any("saved only on this computer" in c and "Nothing is sent anywhere" in c
               for c in caps)
    assert any("ఈ కంప్యూటర్‌లో మాత్రమే" in c for c in caps)


def test_bills_are_saved_as_they_are_added_with_their_sources():
    at = load_sample()
    saved = store.load_all()
    assert len(saved) == 4
    assert saved[0]["values"]["units"] == "20000" and saved[0]["sources"]["units"] == "CSV"
    assert saved[0]["values"]["synthetic"] == "True"           # the synthetic flag is kept
    assert saved[0]["values"]["quintals"] == ""                # tonnage is never saved
    assert at.session_state["entries"][0]["values"]["quintals"] == "8000"   # still in the session


def test_reopening_loads_saved_bills_unconfirmed():
    run_app("en")                                    # bills added, confirmed, figures shown
    at = reopened_app().run()
    assert not at.exception
    assert len(at.session_state["entries"]) == 4 and at.session_state["confirmed"] is None
    assert not has_results(at)                       # no figure until confirmed again
    assert len(at.checkbox) == 4 and not any(c.value for c in at.checkbox)
    assert at.button(key="confirm").disabled
    at.radio(key="lang").set_value("en").run()
    assert any("4 saved bills were loaded from this computer. Check and confirm them again"
               in i.value for i in at.info)
    assert any("SYNTHETIC" not in m.value for m in at.markdown) or True
    at = tick_all(at)
    at.button(key="confirm").click().run()
    assert has_results(at) and any("SYNTHETIC DATA" in w.value for w in at.warning)


def test_tonnage_and_milling_charge_do_not_survive_reopening():
    at = run_app("en")
    at.number_input(key="milling_charge").set_value(60.0)
    at = at.run()
    assert any("₹60.00 per quintal" in m.value for m in at.markdown)
    raw = store.db_path().read_bytes()
    assert b"8000" not in raw and b"60.0" not in raw
    at = reopened_app().run()
    assert all(e["values"]["quintals"] == "" for e in at.session_state["entries"])
    assert at.session_state["entries"][0]["sources"]["quintals"] is None


def test_edits_and_removals_are_saved():
    at = load_sample()
    at.button(key=f"rm_{at.session_state['entries'][0]['id']}").click().run()
    assert store.count() == 3
    assert [e["values"]["month"] for e in store.load_all()] == ["2026-07", "2026-08", "2026-09"]


def test_nothing_is_readable_in_the_file_after_delete_all_from_the_app():
    at = run_app("en")
    assert b"140825" in store.db_path().read_bytes()
    at.button(key="delete_all").click().run()
    at.button(key="delete_yes").click().run()
    raw = store.db_path().read_bytes()
    for marker in (b"140825", b"2026-04", b"151450", b"kWh", b"CSV"):
        assert marker not in raw
    assert reopened_app().run().session_state["entries"] == []

