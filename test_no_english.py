"""After the label pass: no user-visible English outside text.py, Telugu
everywhere when Telugu is chosen, and glossary terms used consistently."""
import ast
import re
from pathlib import Path

import pandas as pd
import pytest

import entry as en
import review_sheet
import season as sn
import summary
import text
from conftest import fresh_app
from display import (checks_table, groups_table, plan_table, plan_totals, recompute_table,
                     seasonal_table, tonnage_table)
from engine import Bill, BillError, analyse, bills_from_records, tariff_display

HERE = Path(__file__).parent
TELUGU = re.compile(r"[ఀ-౿]")
LATIN_WORD = re.compile(r"[A-Za-z]{2,}")

# Latin-script tokens that are units, codes or names, not English wording.
NOT_WORDING = {
    "kWh", "kVAh", "kW", "kVA", "LT", "HT", "MF", "FPPCA", "CSV", "HTML", "PDF", "FY",
    "YYYY", "MM", "True", "False", "te", "en", "pp", "clause",
}


# --- 1. static: no English string literal outside text.py ---------------------------

NOT_UI_FILES = {
    "text.py",            # the one place wording lives
    "review_sheet.py",    # a tool for the reviewer, not part of the app
    "extract.py",         # step 9, not wired into the app yet
    "conftest.py",
}
TWO_WORDS = re.compile(r"[A-Za-z]{2,} [A-Za-z(]{2,}")
SQL = re.compile(r"^\s*(CREATE|SELECT|INSERT|DELETE|PRAGMA|BEGIN|COMMIT|ROLLBACK|VACUUM)\b")
MARKUP = re.compile(r"<[a-zA-Z!/]|@page")
PROGRAMMER_ONLY = {"Unknown source '", "'. Use one of: "}   # a coding mistake, never shown to a user


def english_literals(path: Path) -> list:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body \
                and isinstance(node.body[0], ast.Expr) \
                and isinstance(node.body[0].value, ast.Constant):
            skip.add(id(node.body[0].value))                       # docstrings
        if isinstance(node, ast.Dict):                              # tariff config descriptions
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and k.value in ("what", "source", "page"):
                    skip.update(id(n) for n in ast.walk(v))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in skip and TWO_WORDS.search(node.value):
            v = node.value
            if SQL.search(v) or MARKUP.search(v) or v in PROGRAMMER_ONLY:
                continue
            found.append(f"{path.name}:{node.lineno}: {v[:70]!r}")
    return found


def app_modules():
    return sorted(p for p in HERE.glob("*.py")
                  if p.name not in NOT_UI_FILES and not p.name.startswith("test_"))


def test_no_english_sentence_is_written_outside_text_py():
    found = [hit for path in app_modules() for hit in english_literals(path)]
    assert found == []


def test_the_scan_would_catch_a_stray_english_string(tmp_path):
    stray = tmp_path / "stray.py"
    stray.write_text('import streamlit as st\nst.caption("Confirm all bills and calculate")\n')
    assert len(english_literals(stray)) == 1


def test_tariff_config_descriptions_are_mirrored_in_text_py():
    """The scan skips the tariff config's own descriptions; what the user sees for them
    comes from text.py, and the two must agree."""
    from engine import TARIFF_NOTES, tariff_table
    for r in tariff_table():
        assert text.w(f"rule.{r['conn']}.{r['key']}", "en") == r["what"]
    for i, n in enumerate(TARIFF_NOTES, 1):
        assert text.w(f"rule.note.{i}", "en") == n["what"]


def test_page_calls_never_pass_a_literal_string():
    """Every st.* call in app.py that shows words takes them from text.py."""
    tree = ast.parse((HERE / "app.py").read_text(encoding="utf-8"))
    shows = {"title", "header", "subheader", "caption", "markdown", "write", "info", "warning",
             "error", "success", "button", "checkbox", "selectbox", "text_input",
             "number_input", "radio", "expander", "tabs", "file_uploader", "download_button",
             "form_submit_button"}
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in shows and node.args:
            first = node.args[0]
            literals = [first] if isinstance(first, ast.Constant) else [
                n for n in ast.walk(first) if isinstance(n, ast.Constant)]
            for lit in literals:
                if isinstance(lit.value, str) and LATIN_WORD.search(lit.value) \
                        and not re.fullmatch(r"[a-z_.]+", lit.value):     # text keys are fine
                    bad.append((node.lineno, lit.value))
    assert bad == []


# --- 2. at run time: Telugu chosen means Telugu shown --------------------------------

def english_allowed_on_a_telugu_page():
    """English that is deliberately shown beside the Telugu: the language switch,
    notices about where data is kept, delete buttons and the glossary."""
    allowed = [text.s(k, "en") for k in ("storage.note", "tonnage.privacy", "storage.deleted",
                                         "storage.confirm_delete")]
    allowed += [text.w(k, "en") for k in ("ui.language", "ui.delete_all", "ui.delete_yes",
                                          "ui.cancel", "ui.include_tonnage", "ui.glossary_title",
                                          "ui.term", "ui.meaning")]
    for g in text.GLOSSARY:
        allowed += [g["term"]["en"], g["meaning"]["en"]]
    return sorted(allowed, key=len, reverse=True)


def stray_english(value) -> list:
    s = str(value)
    for ok in english_allowed_on_a_telugu_page():
        s = s.replace(ok, " ")
    s = re.sub(r"\bHT11\b|\bp\. ", " ", s)
    return [w for w in LATIN_WORD.findall(s) if w not in NOT_WORDING]


def visible_strings(at) -> list:
    out = []
    for kind in ("title", "header", "subheader", "caption", "markdown", "info", "warning",
                 "error", "success"):
        out += [(kind, e.value) for e in getattr(at, kind)]
    for kind in ("button", "checkbox", "selectbox", "text_input", "number_input", "radio"):
        out += [(kind + " label", e.label) for e in getattr(at, kind)]
    out += [("tab", tab.label) for tab in at.tabs]
    out += [("expander", e.label) for e in at.expander]
    for df in at.dataframe:
        frame = df.value
        out += [("table header", c) for c in frame.columns]
        out += [("table cell", v) for col in frame.columns for v in frame[col] if isinstance(v, str)]
    return out


def telugu_page_with_everything_showing():
    at = fresh_app().run()
    at.button(key="load_sample").click().run()
    for c in at.checkbox:
        c.check()
    at = at.run()
    at.button(key="confirm").click().run()
    at.selectbox(key="season_start").set_value(4)
    at.selectbox(key="season_len").set_value(3)
    at.number_input(key="milling_charge").set_value(60.0)
    at = at.run()
    assert not at.exception
    return at


def test_telugu_page_shows_no_stray_english():
    at = telugu_page_with_everything_showing()
    seen = visible_strings(at)
    assert len(seen) > 300
    stray = [(kind, value, words) for kind, value in seen
             for words in [stray_english(value)] if words and value != "VyayaDrishti"]
    assert stray == []


def test_telugu_page_before_any_bill_shows_no_stray_english():
    at = fresh_app().run()
    stray = [(k, v) for k, v in visible_strings(at) if stray_english(v)]
    assert stray == []


def test_telugu_messages_show_no_stray_english():
    at = fresh_app().run()
    at.text_input(key="form_month").set_value("July")
    at.button(key="add_typed").click()
    at = at.run()
    assert at.error and not at.exception
    stray = [(k, v, stray_english(v)) for k, v in visible_strings(at) if stray_english(v)]
    # the only Latin words left are the value the user typed and CSV column names in brackets
    assert all(set(words) <= {"July", "month", "days", "conn", "contracted", "recorded", "units",
                              "billing", "unit"} for _, _, words in stray)
    assert stray, "the message should name the missing fields with their CSV column names"


def test_english_page_still_reads_in_english():
    at = fresh_app().run()
    at.radio(key="lang").set_value("en").run()
    at.button(key="load_sample").click().run()
    assert at.header[0].value == "1. Add bills" and at.header[2].value == "3. Results"
    assert any(b.label == "Confirm all bills and calculate" for b in at.button)
    assert not any(TELUGU.search(h.value) for h in at.header)


def test_every_table_is_in_telugu_when_asked():
    bills, _ = bills_from_records(
        pd.read_csv(HERE / "sample_bills.csv", dtype=str, keep_default_na=False).to_dict("records"))
    import recompute, runs, tonnage
    rows = analyse(bills)
    plan = sn.season_plan(bills, 4, 3)
    tables = [checks_table(rows, "te"), seasonal_table(rows, "te"), plan_table(plan, "te"),
              plan_totals(plan, "te"), groups_table(runs.group_totals(rows), "te"),
              recompute_table([recompute.recompute(b) for b in bills], "te"),
              tonnage_table(tonnage.tonnage_rows(rows, 60.0), "te"), tariff_display("te")]
    for table in tables:
        for row in table:
            for header, cell in row.items():
                assert TELUGU.search(header), header
                assert not stray_english(header) and not stray_english(cell), (header, cell)


def test_tables_have_identical_numbers_in_both_languages():
    bills, _ = bills_from_records(
        pd.read_csv(HERE / "sample_bills.csv", dtype=str, keep_default_na=False).to_dict("records"))
    import recompute, runs, tonnage
    rows, plan = analyse(bills), sn.season_plan(bills, 4, 3)
    num = lambda table: [re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", str(v))
                         for row in table for v in row.values()]
    for build in (lambda l: checks_table(rows, l), lambda l: seasonal_table(rows, l),
                  lambda l: plan_table(plan, l), lambda l: plan_totals(plan, l),
                  lambda l: groups_table(runs.group_totals(rows), l),
                  lambda l: recompute_table([recompute.recompute(b) for b in bills], l),
                  lambda l: tonnage_table(tonnage.tonnage_rows(rows, 60.0), l)):
        assert num(build("en")) == num(build("te"))


def test_error_messages_are_available_in_telugu_with_the_same_numbers():
    cases = [lambda: sn.season_months(4, 2), lambda: sn.season_months(13, 3),
             lambda: sn.season_plan([Bill("2026-04", 30, "LT", 75, 5, 300, "kWh"),
                                     Bill("2027-04", 30, "LT", 75, 5, 300, "kWh")], 4, 3),
             lambda: analyse([Bill("2026-04", 30, "LT", 100, 5, 300, "kWh")]),
             lambda: analyse([Bill("2026-04", 30, "HT11", 150, 5, 300, "kWh")]),
             lambda: analyse([Bill("April", 30, "LT", 75, 5, 300, "kWh")])]
    for case in cases:
        with pytest.raises(BillError) as caught:
            case()
        e = caught.value
        assert str(e) == e.text("en") and TELUGU.search(e.text("te"))
        assert re.findall(r"\d+", e.text("en")) == re.findall(r"\d+", e.text("te"))


# --- 3. field names: English in the CSV, Telugu labels on screen ---------------------

def test_csv_column_names_stay_in_english():
    assert en.FIELD_ORDER[:7] == ["month", "days", "conn", "contracted", "recorded", "units",
                                  "billing_unit"]
    header = (HERE / "sample_bills.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
    assert set(header) <= set(en.FIELD_ORDER) and not TELUGU.search(",".join(header))
    entries, errors = en.entries_from_records([{"బిల్ నెల": "2026-07"}], "CSV", "te")
    assert entries == [] and "month" in errors[0]            # allowed columns are listed in English


def test_form_and_review_table_show_telugu_labels_for_every_field():
    labels = en.labels("te")
    assert set(labels) == set(en.FIELD_ORDER)
    assert all(TELUGU.search(v) or k in ("kwh", "kvah") for k, v in labels.items())
    rows = en.review_rows(en.make_entry({"month": "2026-07", "units": "300"}, "CSV"), "te")
    field, value, source = en.review_columns("te")
    assert (field, value, source) == ("అంశం", "విలువ", "మూలం")
    assert rows[0][field] == labels["month"] + " *" and rows[0][value] == "2026-07"
    assert {r[source] for r in rows} == {"CSV", "నమోదు చేయలేదు"}
    typed = en.review_rows(en.make_entry({"month": "2026-07"}, "typed"), "te")
    assert typed[0][source] == "టైప్ చేసినది"
    at = fresh_app().run()
    shown = {i.label.rstrip(" *") for i in list(at.text_input) + list(at.selectbox)}
    assert set(labels.values()) <= shown


def test_missing_field_message_gives_the_telugu_name_and_the_csv_column():
    msg = en.problems(en.make_entry({"month": "2026-07"}, "typed"), "te")[0]
    assert "బిల్ రోజులు (days)" in msg and "బిల్లింగ్ యూనిట్ (billing_unit)" in msg
    assert "days" in en.problems(en.make_entry({"month": "2026-07"}, "typed"), "en")[0]


# --- 4. glossary terms are used consistently --------------------------------------------

TERMS = [   # (English term, the Telugu the glossary uses for it)
    ("contracted load", "కాంట్రాక్ట్ లోడ్"),
    ("contracted demand", "కాంట్రాక్ట్ డిమాండ్"),
    ("recorded demand", "రికార్డ్ అయిన డిమాండ్"),
    ("billing demand", "బిల్లింగ్ డిమాండ్"),
    ("off-season", "ఆఫ్-సీజన్"),
    ("fixed charge", "స్థిర ఛార్జీ"),
    ("multiplying factor", "మల్టిప్లయింగ్ ఫ్యాక్టర్"),
    ("standby", "స్టాండ్‌బై"),
    ("break-even", "బ్రేక్-ఈవెన్"),
    ("short run", "కొద్దిసేపు రన్"),
    ("short-run", "కొద్దిసేపు రన్"),
    ("energy charge", "యూనిట్ ఛార్జీ"),
    # word stems, because Telugu adds endings (యూనిట్లు, యూనిట్లను, యూనిట్లతో)
    ("billed units", "బిల్ అయిన యూనిట్"),
    ("units billed", "బిల్ అయిన యూనిట్"),
    ("paddy milled", "ధాన్యం"),
    ("not available", "అందుబాటులో లేదు"),
    ("our reading of the tariff", "మా టారిఫ్ అవగాహన"),
    ("our own indicator", "మా సొంత సూచిక"),
    ("power factor", "పవర్ ఫ్యాక్టర్"),
]


def all_pairs():
    pairs = [(k, v["en"], v["te"]) for k, v in {**text.SENTENCES, **text.WORDS}.items()]
    for i, g in enumerate(text.GLOSSARY, 1):
        pairs += [(f"glossary.{i}.term", g["term"]["en"], g["term"]["te"]),
                  (f"glossary.{i}.meaning", g["meaning"]["en"], g["meaning"]["te"])]
    return pairs


def test_glossary_itself_uses_these_terms():
    glossary = " ".join(g["term"]["te"] + " " + g["meaning"]["te"] for g in text.GLOSSARY)
    for _, te in TERMS[:11]:
        assert te in glossary


@pytest.mark.parametrize("english,telugu", TERMS)
def test_the_same_telugu_word_is_used_for_the_same_term_everywhere(english, telugu):
    off = [key for key, en_, te in all_pairs()
           if english in en_.lower() and telugu not in te]
    assert off == []


# --- 5. the review file -------------------------------------------------------------------

def test_review_file_says_where_each_string_appears():
    rows = review_sheet.rows()
    col = review_sheet.COLUMNS.index("Where it appears")
    allowed = {"results", "form", "review table", "summary", "message"}
    for r in rows:
        assert r[col] and set(r[col].split(", ")) <= allowed, r[0]
    used = {a for r in rows for a in r[col].split(", ")}
    assert used == allowed
    assert len(rows) == len(text.SENTENCES) + len(text.WORDS) + 2 * len(text.GLOSSARY)


def test_summary_in_telugu_has_no_stray_english():
    bills, _ = bills_from_records(
        pd.read_csv(HERE / "sample_bills.csv", dtype=str, keep_default_na=False).to_dict("records"))
    html = summary.summary_html(bills, "te", plan=sn.season_plan(bills, 4, 3),
                                include_tonnage=True, milling_charge=60.0)
    from html import unescape
    body = unescape(re.sub(r"<[^>]+>", " ", html[html.index("<body>"):]))
    assert stray_english(body) == []
