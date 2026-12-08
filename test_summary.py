"""Step 10: the printable one-page summary."""
import re
from datetime import date
from html import unescape
from pathlib import Path

import pandas as pd
import pytest
from conftest import fresh_app

import conclude
import season as sn
import summary
import text
from engine import TARIFF, TARIFF_NOTES, Bill, bills_from_records, tariff_table

HERE = Path(__file__).parent
DAY = date(2026, 12, 8)
TELUGU = re.compile(r"[ఀ-౿]")
ZERO = dict(duty=0, other_levies=0, arrears=0, late_fee=0, adjustments=0)


def sample():
    df = pd.read_csv(HERE / "sample_bills.csv", dtype=str, keep_default_na=False)
    bills, errors = bills_from_records(df.to_dict("records"))
    assert errors == []
    return bills


def real_looking(month, recorded=70, units=20000, **kw):
    kw = {**ZERO, **dict(fixed_chg=5625, energy_chg=round(units * 6.7, 2)), **kw}
    kw.setdefault("total", kw["fixed_chg"] + kw["energy_chg"])
    return Bill(month=month, days=30, conn="LT", contracted=75, recorded=recorded, units=units,
                billing_unit="kWh", prev_reading=0, pres_reading=units, mf=1, **kw)


def full_year():
    out = []
    for i in range(12):
        m = (3 + i) % 12 + 1
        month = f"{2026 + (m < 4)}-{m:02d}"
        out.append(real_looking(month, quintals=8000) if m in (4, 5, 6, 11, 12)
                   else real_looking(month, recorded=5, units=300))
    return out


def page(bills=None, lang="en", **kw):
    kw.setdefault("prepared_on", DAY)
    return summary.summary_html(sample() if bills is None else bills, lang, **kw)


def visible(html):
    body = html[html.index("<body>"):]
    return unescape(re.sub(r"<[^>]+>", " ", body))


def numbers(t):
    return re.findall(r"\d(?:[\d,]*\d)?(?:\.\d+)?", t)


# --- contents ---------------------------------------------------------------------

def test_bill_periods_covered_and_missing_months():
    t = visible(page())
    assert "4 bill periods: 2026-04, 2026-07, 2026-08, 2026-09." in t
    assert ("Months with no bill loaded: January, February, March, May, June, October, "
            "November, December.") in t
    assert "All 12 calendar months have a bill." in visible(page(full_year()))


def test_checks_table_is_there_with_the_unexplained_gap():
    d = summary.build(sample(), "en", prepared_on=DAY)
    assert d["checks"]["head"] == ["Month", "Units billed", "Meter reading × MF vs billed units",
                                   "Charge lines vs printed total", "Unexplained amount (₹)",
                                   "Power factor"]
    by = {r[0]: r for r in d["checks"]["rows"]}
    assert by["2026-04"][1:5] == ["20,000 kWh", "matches", "matches", "0.00"]
    assert by["2026-09"][3:5] == ["does not match", "1,000.00"]
    # a dash and a note number in the cell; the note says "not available" and names the fields
    assert by["2026-09"][5] == "— [1]" == by["2026-04"][5]
    assert d["notes"] == ["[1] not available (not entered: kWh consumed, kVAh consumed)"]
    assert "[1] not available (not entered: kWh consumed, kVAh consumed)" in visible(page())
    assert "A check matches when the two figures agree to within 1." in visible(page())


def test_missing_inputs_show_as_not_available_with_the_field_named():
    d = summary.build([Bill("2026-07", 30, "LT", 75, 5, 300, "kWh")], "en", prepared_on=DAY)
    row = d["checks"]["rows"][0]
    assert (row[2], row[3], row[4], row[5]) == ("— [1]", "— [2]", "— [2]", "— [3]")
    assert d["notes"][0] == ("[1] not available (not entered: previous meter reading, present "
                             "meter reading, multiplying factor)")
    assert d["notes"][2] == "[3] not available (not entered: kWh consumed, kVAh consumed)"
    assert len(d["notes"]) == 3
    assert all(re.fullmatch(r"\[\d\] not available \(not entered: .+\)", n) for n in d["notes"])
    assert d["groups"]["rows"][0][4] == "not available (not entered for: 2026-07)"


def test_standby_and_run_totals():
    d = summary.build(sample(), "en", prepared_on=DAY)
    assert d["groups"]["rows"] == [
        ["Standby months", "2", "2026-07, 2026-09", "600 kWh", "11,250.00", "4,020.00"],
        ["Run months", "2", "2026-04, 2026-08", "20,850 kWh", "11,250.00", "139,695.00"]]


def test_no_season_chosen_is_said_in_one_line():
    d = summary.build(sample(), "en", prepared_on=DAY)
    assert d["season"] == ["No season was chosen, so no seasonal comparison is shown."]
    assert "No season was chosen" in visible(page())


def test_chosen_season_comparison_is_the_same_as_on_screen():
    bills = sample()
    plan = sn.season_plan(bills, 4, 3)
    d = summary.build(bills, "en", plan=plan, prepared_on=DAY)
    assert d["season"] == sn.explain_plan(plan, "en")
    assert d["season_limits"] == sn.limits("en")
    t = visible(page(bills, plan=plan))
    assert "₹166,215.00" in t and "₹159,052.50" in t and "₹7,162.50 lower" in t
    assert "2026-08" in t and "₹262.50 HIGHER" in t and "one month's notice" in t
    assert not re.search(r"\bbest\b|recommend(?!ation)|should", " ".join(d["season"]), re.I)


def test_tariff_values_with_page_and_verified_status(monkeypatch):
    d = summary.build(sample(), "en", prepared_on=DAY)
    rows = d["tariff"]["rows"]
    assert len(rows) == len(tariff_table()) + len(TARIFF_NOTES) == 21
    assert d["tariff"]["head"] == ["Connection", "Rule", "Value", "Source page", "Verified"]
    assert ["LT", "Energy charge, Rs per unit", "6.7", "page not recorded", "not yet"] in rows
    assert ["LT", "Off-season energy charge, Rs per unit", "7.45", "pp. 183-184, clause 1.3.2",
            "not yet"] in rows
    assert ["HT11", "Minimum energy, kVAh per kVA of billing demand", "50", "p. 208",
            "not yet"] in rows
    assert any(r[1].startswith("ASSUMPTION") and r[3] == "our assumption, not from the order"
               for r in rows)
    assert all(r[4] == "not yet" for r in rows)
    monkeypatch.setitem(TARIFF["LT"]["energy"], "verified", True)
    rows = summary.build(sample(), "en", prepared_on=DAY)["tariff"]["rows"]
    assert ["LT", "Energy charge, Rs per unit", "6.7", "page not recorded", "yes"] in rows


def test_tariff_rule_names_in_text_py_match_the_config():
    for r in tariff_table():
        assert text.w(f"rule.{r['conn']}.{r['key']}", "en") == r["what"]
    for i, n in enumerate(TARIFF_NOTES, 1):
        assert text.w(f"rule.note.{i}", "en") == n["what"]


def test_cannot_conclude_list_is_on_the_summary():
    cc = conclude.cannot_conclude("en")
    t = visible(page())
    assert cc["title"] in t and cc["closing"] in t and len(cc["items"]) == 10
    assert all(item in t for item in cc["items"])


# --- tonnage only if the box is ticked ---------------------------------------------

def test_tonnage_is_left_out_unless_the_box_is_ticked():
    d = summary.build(sample(), "en", milling_charge=60.0, prepared_on=DAY)
    assert d["tonnage"] is None
    t = visible(page(milling_charge=60.0))
    assert "quintal" not in t.lower().replace(conclude.cannot_conclude("en")["items"][9].lower(), "")
    assert "8,000" not in t and "Paddy milled" not in t and "29.33" not in t
    for odd in (None, 0, "yes", 1):
        assert summary.build(sample(), "en", include_tonnage=odd, prepared_on=DAY)["tonnage"] is None


def test_tonnage_appears_when_the_box_is_ticked():
    d = summary.build(sample(), "en", include_tonnage=True, milling_charge=60.0, prepared_on=DAY)
    ton = d["tonnage"]
    assert ton["head"][:6] == ["Month", "Paddy milled (quintals)", "Fixed ₹ per quintal",
                               "Variable ₹ per quintal", "Units per quintal",
                               "Standby cost ₹ (fixed / variable)"]
    by = {r[0]: r for r in ton["rows"]}
    assert by["2026-04"] == ["2026-04", "8,000", "0.70", "16.90", "2.50 kWh", "", "29.33%"]
    assert by["2026-07"][1:6] == ["not entered", "", "", "", "5,625.00 / 2,028.00"]
    # notes are numbered once for the whole month table; [1] is the power-factor reason
    assert by["2026-08"][2:5] == ["— [2]"] * 3
    assert d["notes"] == ["[1] not available (not entered: kWh consumed, kVAh consumed)",
                          "[2] not available (not entered: paddy milled (quintals))"]
    html = summary.render(d)
    assert html.count("<table") == 3           # month table (checks + tonnage), groups, tariff
    assert html.count("2026-04</td>") == 1
    t = visible(page(include_tonnage=True, milling_charge=60.0))
    assert "Paddy milled and electricity per quintal (included at the user's choice)" in t


# --- banner, date, prepared line, no identity ---------------------------------------

def test_synthetic_banner_only_when_a_loaded_bill_is_synthetic():
    assert 'class="banner"' in page() and "SYNTHETIC DATA" in visible(page())
    real = page([real_looking("2026-04")])
    assert 'class="banner"' not in real and "SYNTHETIC" not in visible(real)
    mixed = [real_looking("2026-04"), real_looking("2026-05", synthetic=True)]
    assert 'class="banner"' in page(mixed)


def test_date_and_prepared_line():
    t = visible(page())
    assert "Prepared on: 2026-12-08" in t
    assert "Prepared from figures entered and confirmed by the user." in t
    assert date.today().isoformat() in visible(summary.summary_html(sample(), "en"))


def test_no_consumer_number_name_or_address():
    for lang in ("en", "te"):
        t = visible(page(full_year(), lang, include_tonnage=True)).lower()
        for word in ("consumer", "address", "service no", "service number", "usc", "వినియోగదారు పేరు",
                     "చిరునామా"):
            assert word not in t
    assert not {"consumer_no", "consumer_number", "name", "address"} & set(Bill.__dataclass_fields__)


# --- print-friendly page, no PDF library, black and white ---------------------------

def test_page_is_self_contained_html_the_browser_can_print():
    html = page()
    assert html.startswith("<!DOCTYPE html>") and '<meta charset="utf-8">' in html
    assert "@page { size: A4 portrait" in html and "@media print" in html
    assert 'onclick="window.print()"' in html and 'class="no-print"' in html
    assert not re.search(r"(src|href)\s*=", html)              # nothing loaded from anywhere
    assert "<script" not in html


def test_no_pdf_library_is_used():
    src = (HERE / "summary.py").read_text(encoding="utf-8") + (HERE / "app.py").read_text("utf-8")
    assert not re.search(r"reportlab|fpdf|weasyprint|pdfkit|xhtml2pdf|PyPDF|pypdf", src)


def test_page_is_black_and_white_only():
    css = summary.CSS
    colours = set(re.findall(r"#[0-9a-fA-F]{3,6}\b", css))
    assert colours == {"#000", "#fff"}
    assert not re.search(r"rgb|hsl|\b(red|green|blue|orange|yellow|gray|grey)\b", css)
    assert "background-image" not in css


def test_cell_text_is_escaped():
    d = summary.build(sample(), "en", prepared_on=DAY)
    d["periods"] = ["<b>x</b> & y"]
    assert "&lt;b&gt;x&lt;/b&gt; &amp; y" in summary.render(d)


# --- language chosen on screen --------------------------------------------------------

def test_telugu_page_is_in_telugu_with_the_same_numbers_as_english():
    bills = full_year()
    plan = sn.season_plan(bills, 4, 3)
    kw = dict(plan=plan, include_tonnage=True, milling_charge=60.0, prepared_on=DAY)
    en, te = summary.build(bills, "en", **kw), summary.build(bills, "te", **kw)
    assert te["title"] == "వ్యయదృష్టి: విద్యుత్ బిల్లు తనిఖీ సారాంశం"
    assert all(TELUGU.search(h) for h in te["h"].values())
    assert all(TELUGU.search(c) for c in te["checks"]["head"] + te["tariff"]["head"])
    assert numbers(visible(summary.render(en))) == numbers(visible(summary.render(te)))
    assert '<html lang="te">' in summary.render(te)


def test_telugu_page_has_no_stray_english_sentences():
    t = visible(page(full_year(), "te", plan=sn.season_plan(full_year(), 4, 3)))
    for phrase in ("matches", "not available", "not entered", "not yet", "Month", "Rule",
                   "Standby", "Printed", "page not recorded", "Prepared"):
        assert phrase not in t


# --- two sheets, 9 pt ------------------------------------------------------------------

def sheets(html):
    a, b = html.index('<div class="sheet" id="sheet1">'), html.index('<div class="sheet" id="sheet2">')
    return visible("<body>" + html[a:b]), visible("<body>" + html[b:])


def worst_case():
    """A full year, a season chosen, tonnage ticked, four months marked HIGHER, one
    short-run month and one bill with almost nothing entered."""
    bills = full_year()
    bills[4] = real_looking("2026-08", recorded=70, units=850)
    bills[5] = Bill("2026-09", 30, "LT", 75, 70, 20000, "kWh", quintals=8000)
    return bills, dict(plan=sn.season_plan(bills, 4, 3), include_tonnage=True,
                       milling_charge=60.0, prepared_on=DAY)


def test_sheet_1_has_the_figures_and_sheet_2_has_the_basis():
    bills = sample()
    one, two = sheets(page(bills, plan=sn.season_plan(bills, 4, 3), include_tonnage=True))
    for part in ("SYNTHETIC DATA", "Bill periods covered", "Checks on each bill",
                 "Standby months and run months", "Seasonal declaration", "₹166,215.00",
                 "Paddy milled (quintals)", "Prepared on: 2026-12-08",
                 "Prepared from figures entered and confirmed by the user.",
                 "Sheet 1 of 2: the figures"):
        assert part in one
    for part in ("Tariff values used", "pp. 183-184, clause 1.3.2", "not yet",
                 "What this comparison cannot tell you", "What this tool cannot conclude",
                 "Sheet 2 of 2: the basis", "Prepared on: 2026-12-08"):
        assert part in two
    assert "Tariff values used" not in one and "What this tool cannot conclude" not in one.replace(
        "See sheet 2 for what this tool cannot conclude.", "")
    assert "Checks on each bill" not in two and "₹166,215.00" not in two


def test_foot_of_sheet_1_points_to_sheet_2():
    html = page()
    one, _ = sheets(html)
    assert one.strip().endswith("See sheet 2 for what this tool cannot conclude.")
    assert '<p class="foot">See sheet 2 for what this tool cannot conclude.</p></div>' in html
    te_one, _ = sheets(page(lang="te"))
    assert te_one.strip().endswith("షీట్ 2 చూడండి.")


def test_the_four_season_limits_are_back_on_sheet_2():
    bills = sample()
    d = summary.build(bills, "en", plan=sn.season_plan(bills, 4, 3), prepared_on=DAY)
    assert d["season_limits"] == sn.limits("en") and len(d["season_limits"]) == 4
    _, two = sheets(summary.render(d))
    assert all(line in two for line in sn.limits("en"))
    none = summary.build(bills, "en", prepared_on=DAY)
    assert none["season_limits"] == []                       # no comparison, so no limits of it
    assert "What this comparison cannot tell you" not in visible(summary.render(none))


def test_full_cannot_conclude_list_is_on_sheet_2():
    _, two = sheets(page())
    cc = conclude.cannot_conclude("en")
    assert all(item in two for item in cc["items"]) and cc["closing"] in two


def test_body_text_is_never_smaller_than_9_pt():
    assert summary.BODY_PT == 9
    sizes = [float(x) for x in re.findall(r"font-size:\s*([\d.]+)pt", summary.CSS)]
    assert sizes and min(sizes) >= 9
    assert re.search(r"body \{[^}]*font-size: 9pt", summary.CSS)
    assert not re.search(r"font-size:\s*[\d.]+(px|em|rem|%)|font:\s*\d", summary.CSS)
    assert "<small" not in page() and "font-size" not in page()[page().index("<body>"):]


def test_sheets_are_separated_by_a_page_break():
    assert ".sheet + .sheet { break-before: page" in summary.CSS
    assert summary.SHEET_MM == (194, 281) and ".sheet { width: 194mm" in summary.CSS
    assert page().count('class="sheet"') == 2


CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


@pytest.mark.skipif(not CHROME.exists(), reason="Chrome is needed to print the page for real")
@pytest.mark.parametrize("lang", ["te", "en"])
@pytest.mark.parametrize("case", ["sample", "worst"])
def test_printed_summary_is_exactly_two_sheets(tmp_path, lang, case):
    """Measured fit: Chrome prints the page to PDF and the pages are counted.
    Two means sheet 1 and sheet 2 each fit on one A4 sheet (they are separated by a
    forced page break, so an overflow of either would give three or more)."""
    import subprocess
    if case == "worst":
        bills, kw = worst_case()
    else:
        bills, kw = sample(), dict(prepared_on=DAY)
    src, pdf = tmp_path / "summary.html", tmp_path / "summary.pdf"
    src.write_text(summary.summary_html(bills, lang, **kw), encoding="utf-8")
    subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", src.as_uri()], check=True, timeout=120,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pages = len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))
    assert pages == 2


# --- in the app ---------------------------------------------------------------------------

def test_app_builds_the_summary_only_with_results():
    at = fresh_app().run()
    at.button(key="load_sample").click().run()
    heading = text.w("res.h_summary", "te")
    assert not any(s.value == heading for s in at.subheader)
    for c in at.checkbox:
        c.check()
    at = at.run()
    at.button(key="confirm").click().run()
    assert not at.exception
    assert any(s.value == heading for s in at.subheader)
    at.selectbox(key="season_start").set_value(4)
    at.selectbox(key="season_len").set_value(3)
    at.checkbox(key="include_tonnage").check()
    at = at.run()
    assert not at.exception
