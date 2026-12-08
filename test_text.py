"""Step 8: every sentence in one module, Telugu and English side by side, with
the same numbers in the same order; a glossary; a review file for the team."""
import csv
import re
import string
from pathlib import Path

import pytest

import engine
import recompute
import review_sheet
import runs
import season
import text
import tonnage

HERE = Path(__file__).parent
TELUGU = re.compile(r"[ఀ-౿]")
ALL = {**text.SENTENCES, **text.WORDS}


def placeholders(template):
    """[(name, format spec), ...] in the order they appear."""
    return [(name, spec) for _, name, spec, _ in string.Formatter().parse(template)
            if name is not None]


def literal_digits(template):
    """Digits typed into the sentence itself (outside the {placeholders})."""
    return re.findall(r"\d+", "".join(lit for lit, _, _, _ in string.Formatter().parse(template)))


# --- one module, one entry per sentence, both languages side by side ---------------

@pytest.mark.parametrize("key", sorted(ALL))
def test_every_entry_has_telugu_and_english(key):
    e = ALL[key]
    assert set(e) == {"en", "te"} and e["en"].strip() and e["te"].strip()
    assert not TELUGU.search(e["en"])
    assert TELUGU.search(e["te"]) or key in ("src.CSV",)          # an acronym stays as it is


@pytest.mark.parametrize("key", sorted(text.SENTENCES))
def test_every_template_has_the_same_placeholders_in_the_same_order(key):
    e = text.SENTENCES[key]
    assert placeholders(e["en"]) == placeholders(e["te"])


@pytest.mark.parametrize("key", sorted(ALL))
def test_every_entry_has_the_same_literal_digits_in_the_same_order(key):
    e = ALL[key]
    assert literal_digits(e["en"]) == literal_digits(e["te"])


@pytest.mark.parametrize("key", sorted(text.SENTENCES))
def test_every_rupee_amount_is_formatted_with_two_decimals(key):
    for lang in text.LANGS:
        for spec in re.findall(r"₹\{[a-z_]+(?::([^}]*))?\}", text.SENTENCES[key][lang]):
            assert spec == ",.2f"


def test_modules_take_their_wording_from_the_one_module():
    assert engine.TEXT == text.table("bill") and season.TEXT == text.table("season")
    assert runs.TEXT == text.table("group") and tonnage.TEXT == text.table("tonnage")
    assert {k: v for k, v in recompute.TEXT["te"].items() if isinstance(v, str)} == \
        text.table("recompute")["te"]
    assert season.LIMITS == text.numbered("season.limit")
    assert engine.FIELD_NAMES == text.words("field")
    assert tonnage.PRIVACY_NOTE is text.SENTENCES["tonnage.privacy"]


def test_no_telugu_wording_lives_outside_the_text_module():
    for path in HERE.glob("*.py"):
        if path.name == "text.py" or path.name.startswith("test_"):
            continue
        assert not TELUGU.search(path.read_text(encoding="utf-8")), path.name


def test_every_table_key_used_in_code_exists():
    used = {
        "bill": ["split", "units_ok", "units_bad", "qty_bad", "total_ok", "total_bad",
                 "off_lower", "off_higher", "off_same", "short_run", "pf", "na", "na_zero"],
        "season": ["label", "partial", "already", "totals_fwd", "totals_rev", "diff_lower",
                   "diff_higher", "diff_same", "higher", "r_demand", "r_units", "short_extra",
                   "short_total", "conflict"],
        "group": ["none", "fixed", "fixed_na"],
        "recompute": ["outside", "fixed", "fixed_excess", "energy", "energy_min", "match",
                      "mismatch", "na", "tod_note", "tod_ok", "tod_bad", "tod_na", "left_out"],
        "tonnage": ["fixed", "variable", "units", "na", "zero", "standby", "standby_na",
                    "charge", "flag_wait", "flag_above", "flag_below", "flag_none"],
    }
    for prefix, names in used.items():
        have = set(text.table(prefix)["en"])
        have.discard("privacy")
        assert have == set(names) or (prefix == "season" and have == set(names) - {"label"} | {"season"}), prefix


# --- no language model at run time -------------------------------------------------

def test_no_language_model_or_network_code_is_reachable_from_the_app():
    for name in ("app.py", "engine.py", "entry.py", "season.py", "runs.py", "recompute.py",
                 "tonnage.py", "display.py", "text.py"):
        src = (HERE / name).read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(requests|ollama|openai|anthropic|extract|"
                             r"urllib|http|socket)\b", src, re.M), name


def test_same_input_always_gives_the_same_sentences():
    from engine import Bill, analyse, explain
    b = Bill("2026-07", 30, "LT", 75, 70, 850, "kWh", prev_reading=0, pres_reading=850, mf=1)
    first = [explain(analyse([b])[0], lang) for lang in text.LANGS]
    assert all([explain(analyse([b])[0], lang) for lang in text.LANGS] == first for _ in range(5))


# --- glossary -----------------------------------------------------------------------

def test_glossary_covers_the_unavoidable_tariff_terms_in_both_languages():
    terms = " | ".join(g["term"]["en"] for g in text.GLOSSARY)
    for needed in ("Contracted load", "Recorded demand", "Billing demand", "Off-season"):
        assert needed in terms
    for g in text.GLOSSARY:
        for part in ("term", "meaning"):
            assert g[part]["en"].strip() and TELUGU.search(g[part]["te"])
            assert not TELUGU.search(g[part]["en"])
            assert not re.search(r"\d", g[part]["en"] + g[part]["te"])   # no numbers to drift


# --- review file --------------------------------------------------------------------

def test_review_file_lists_every_telugu_string_with_its_english(tmp_path):
    n = review_sheet.write_sheet(tmp_path / "sheet.csv")
    assert n == len(text.SENTENCES) + len(text.WORDS) + 2 * len(text.GLOSSARY)
    with open(tmp_path / "sheet.csv", encoding="utf-8-sig", newline="") as f:
        got = list(csv.reader(f))
    assert got[0] == review_sheet.COLUMNS
    by_key = {r[0]: dict(zip(review_sheet.COLUMNS, r)) for r in got[1:]}
    assert len(by_key) == n
    for key, e in ALL.items():
        assert by_key[key]["English"] == e["en"] and by_key[key]["Telugu"] == e["te"]
        assert by_key[key]["Corrected Telugu (reviewer fills in)"] == ""    # reviewer columns
        assert by_key[key]["Reviewer note"] == ""                           # start empty
    assert by_key["glossary.1.term"]["Telugu"] == text.GLOSSARY[0]["term"]["te"]


def test_review_file_in_the_folder_is_up_to_date():
    with open(HERE / "telugu_review.csv", encoding="utf-8-sig", newline="") as f:
        on_disk = [r[:6] for r in csv.reader(f)][1:]
    assert on_disk == [r[:6] for r in review_sheet.rows()]


def test_telugu_wording_is_unchanged_since_the_team_locked_it():
    """After the native-speaker review the team runs `python review_sheet.py --lock`.
    From then on this fails if any Telugu string is changed without a new lock."""
    if not review_sheet.LOCK.exists():
        pytest.skip("Telugu wording has not been reviewed and locked yet")
    assert review_sheet.LOCK.read_text(encoding="utf-8").strip() == \
        review_sheet.telugu_fingerprint()
