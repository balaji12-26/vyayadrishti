"""Step 11: the 'what this tool cannot conclude' panel."""
import re
from pathlib import Path

import pytest
from conftest import fresh_app

import conclude
import text
from engine import TARIFF, tariff_table

HERE = Path(__file__).parent


def numbers(t):
    return re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", t)


def test_panel_sentences_live_in_text_py():
    assert text.SENTENCES["cannot.title"]["en"] == "What this tool cannot conclude"
    assert len(text.numbered("cannot.item")["en"]) == len(text.numbered("cannot.item")["te"]) == 10
    cc = conclude.cannot_conclude("en")
    plain = [t for t in text.numbered("cannot.item")["en"] if "{" not in t]
    assert all(t in cc["items"] for t in plain)
    assert cc["closing"] == text.SENTENCES["cannot.closing"]["en"]


def test_panel_covers_the_three_things_the_tool_never_does():
    items = " ".join(conclude.cannot_conclude("en")["items"])
    assert "Whether the DISCOM made a billing error" in items
    assert "does not match our reading of the tariff" in items
    assert "promises no savings" in items
    assert "gives no electrical advice" in items


def test_panel_names_what_is_not_modelled_and_what_is_only_read_from_the_bill():
    items = " ".join(conclude.cannot_conclude("en")["items"])
    for part in ("time-of-day rates", "customer charge", "excess-energy multipliers",
                 "minimum energy in the off-season", "LT connections above 75 kW",
                 "electricity duty, FPPCA, true-up", "never computed or checked",
                 "\"not available\"; nothing is estimated"):
        assert part in items


def test_panel_states_how_many_tariff_values_are_unverified_from_the_config(monkeypatch):
    n = len(tariff_table())
    item = conclude.cannot_conclude("en")["items"][5]
    assert f"reading of the order for FY 2026-27; {n} of the {n} values are not yet verified" in item
    monkeypatch.setitem(TARIFF["LT"]["energy"], "verified", True)
    assert f"{n - 1} of the {n} values" in conclude.cannot_conclude("en")["items"][5]


def test_panel_says_it_checks_neither_eligibility_nor_efficiency():
    items = conclude.cannot_conclude("en")["items"]
    assert items[8] == ("Whether your connection qualifies for seasonal billing, or is in the "
                        "right tariff category. The tool takes the category you entered and "
                        "does not check eligibility.")
    assert items[9] == ("Whether the mill uses more electricity than it should. The tool "
                        "compares a month only with the mill's own other months and uses no "
                        "outside benchmark.")
    te = conclude.cannot_conclude("te")["items"]
    assert len(te) == 10 and all(re.search(r"[\u0C00-\u0C7F]", x) for x in te[8:])


def test_panel_closing_sends_the_reader_to_people_who_can_decide():
    c = conclude.cannot_conclude("en")["closing"]
    assert "DISCOM" in c and "accountant" in c and "licensed electrician" in c


def test_panel_has_identical_numbers_in_both_languages():
    en, te = conclude.cannot_conclude("en"), conclude.cannot_conclude("te")
    assert len(en["items"]) == len(te["items"])
    assert [numbers(x) for x in en["items"]] == [numbers(x) for x in te["items"]]
    assert all(re.search(r"[ఀ-౿]", x) for x in te["items"] + [te["title"], te["closing"]])


# --- on every results page ---------------------------------------------------------

def results_app(lang):
    at = fresh_app().run()
    at.button(key="load_sample").click().run()
    if lang != "te":
        at.radio(key="lang").set_value(lang).run()
    before = [m.value for m in at.markdown]
    for c in at.checkbox:
        c.check()
    at = at.run()
    at.button(key="confirm").click().run()
    assert not at.exception
    return before, at


@pytest.mark.parametrize("lang", ["te", "en"])
def test_panel_is_shown_whenever_results_are_shown(lang):
    cc = conclude.cannot_conclude(lang)
    before, at = results_app(lang)
    shown = [m.value for m in at.markdown]
    assert f"**{cc['title']}**" not in before                 # no results yet, no panel
    assert f"**{cc['title']}**" in shown and cc["closing"] in shown
    assert all(f"- {item}" in shown for item in cc["items"])
    # the panel comes before any computed figure
    first_figure = min(i for i, t in enumerate(shown) if "₹" in t)
    assert shown.index(f"**{cc['title']}**") < first_figure


def test_panel_stays_when_a_season_is_chosen():
    _, at = results_app("en")
    at.selectbox(key="season_start").set_value(4)
    at.selectbox(key="season_len").set_value(3)
    at = at.run()
    assert "**What this tool cannot conclude**" in [m.value for m in at.markdown]


def test_results_are_only_rendered_through_the_one_place_that_shows_the_panel():
    src = (HERE / "app.py").read_text(encoding="utf-8")
    results = src[src.index('st.header(t("page.h_results"))'):]
    assert results.count("analyse(") == 1
    assert results.index("show_cannot_conclude(lang)") < results.index("analyse(")
