"""Step 10: the printable summary for the owner's accountant or electrician.
A self-contained HTML page the browser can print or save as PDF. No PDF
library, no network, no colour: black on white only. At most two sheets, body
text 9 pt:
  sheet 1, the figures; its foot points to sheet 2, so the figures never
  travel without the limits;
  sheet 2, the basis: tariff values, what the seasonal comparison cannot tell
  you, and the full cannot-conclude list.

Contents: bill periods covered and months missing; the checks table; standby
and run totals; the seasonal comparison for the season the user chose (or a
line saying none was chosen); tariff values used with their verified status;
the cannot-conclude list; a synthetic-data banner when it applies; the date
and the "prepared from" line. Tonnage and per-quintal figures appear only if
the user ticked the include box. The tool never holds a consumer number, name
or address, so none can appear here.
"""
from datetime import date
from html import escape

import conclude
import runs
import season as sn
import text
import tonnage as tn
from engine import (FIELD_NAMES, TARIFF_NOTES, TARIFF_YEAR, TOLERANCE, analyse, fmt_qty,
                    tariff_table)


def _money(x) -> str:
    return f"{x:,.2f}"


def build(bills: list, lang: str = "te", plan: dict = None, include_tonnage: bool = False,
          milling_charge: float = None, lf_limit: float = None,
          prepared_on: date = None) -> dict:
    """Everything the page shows, as plain data. render() turns it into HTML."""
    w = lambda key: text.w(key, lang)
    names = FIELD_NAMES[lang]
    rows = sorted(analyse(bills, lf_limit), key=lambda r: r["month"])

    class Notes:
        """A figure that is not available shows as a dash and a note number in its
        cell. The note under the table says 'not available' and names the fields that
        were not entered. Each reason is written once, so a full year fits on a page."""
        def __init__(self):
            self.reasons = []

        def cell(self, reason: str) -> str:
            if reason not in self.reasons:
                self.reasons.append(reason)
            return f"— [{self.reasons.index(reason) + 1}]"

        def lines(self) -> list:
            return [f"[{i}] {w('sum.na')} ({r})" for i, r in enumerate(self.reasons, 1)]

    def not_entered(fields: list) -> str:
        return f"{w('sum.not_entered')}: {', '.join(names[f] for f in fields)}"

    check_notes = ton_notes = Notes()

    def na(r, what):
        if r["missing"][what]:
            return check_notes.cell(not_entered(r["missing"][what]))
        return check_notes.cell(f"{names[r['zero'][what]]}: {w('sum.is_zero')}")

    def status(r, what, ok):
        if ok is None:
            return na(r, what)
        return w("sum.match") if ok else w("sum.mismatch")

    # --- bill periods -------------------------------------------------------
    groups = runs.group_totals(rows)
    months = [r["month"] for r in rows]
    periods = [text.s("summary.periods", lang, n=len(months), months=", ".join(months))]
    if groups["missing_months"]:
        periods.append(text.s("summary.missing", lang, missing=", ".join(
            sn.MONTH_NAMES[lang][m - 1] for m in groups["missing_months"])))
    else:
        periods.append(text.s("summary.missing_none", lang))

    # --- checks ---------------------------------------------------------------
    checks = {"head": [w("sum.col_month"), w("sum.col_units"), w("sum.col_reading"),
                       w("sum.col_total"), w("sum.col_gap"), w("sum.col_pf")],
              "rows": [[r["month"], f"{fmt_qty(r['units_billed'])} {r['billing_unit']}",
                        status(r, "units", r["units_ok"]), status(r, "total", r["total_ok"]),
                        na(r, "total") if r["total_gap"] is None else _money(r["total_gap"]),
                        na(r, "pf") if r["pf"] is None else f"{r['pf']:.3f}"]
                       for r in rows],
              "note": text.s("summary.tolerance", lang, tol_s=fmt_qty(TOLERANCE))}

    # --- standby and run --------------------------------------------------------
    def printed(x, missing):
        if missing:
            return f"{w('sum.na')} ({w('sum.not_entered_for')}: {', '.join(missing)})"
        return w("sum.none") if x is None else _money(x)

    grp = {"head": [w("sum.col_group"), w("sum.col_count"), w("sum.col_which"),
                    w("sum.col_units"), w("sum.col_fixed_printed"),
                    w("sum.col_energy_printed")],
           "rows": [[runs.LABELS[lang][k], str(groups[k]["n"]),
                     ", ".join(groups[k]["months"]) or w("sum.none"),
                     "; ".join(f"{fmt_qty(v)} {u}" for u, v in groups[k]["units"].items())
                     or w("sum.none"),
                     printed(groups[k]["fixed_printed"], groups[k]["fixed_missing"]),
                     printed(groups[k]["energy_printed"], groups[k]["energy_missing"])]
                    for k in ("standby", "run")]}

    # --- season -------------------------------------------------------------------
    season_lines = ([text.s("summary.season_none", lang)] if plan is None
                    else sn.explain_plan(plan, lang))
    season_limits = [] if plan is None else sn.limits(lang)   # shown with the comparison

    # --- tariff values ---------------------------------------------------------------
    def page(r):
        if r.get("source"):
            return w("sum.assumption_source")
        return r["page"] or w("sum.page_none")

    def verified(r):
        return w("sum.yes") if r["verified"] else w("sum.not_yet")

    tariff_rows = [[w("sum.conn_all") if r["conn"] == "all" else r["conn"],
                    w(f"rule.{r['conn']}.{r['key']}"), f"{r['value']:g}", page(r), verified(r)]
                   for r in tariff_table()]
    tariff_rows += [[w("sum.conn_all"), w(f"rule.note.{i}"), "", page(n), verified(n)]
                    for i, n in enumerate(TARIFF_NOTES, 1)]
    tariff = {"head": [w("sum.col_conn"), w("sum.col_rule"), w("sum.col_value"),
                       w("sum.col_page"), w("sum.col_verified")],
              "rows": tariff_rows,
              "note": text.s("summary.tariff_note", lang, fy=TARIFF_YEAR["label"])}

    # --- tonnage: only if the user ticked the box --------------------------------------
    trows = tn.for_summary(tn.tonnage_rows(rows, milling_charge), include_tonnage)
    ton = None
    if trows:
        def fig(t, which):
            if t["kind"] == "standby_cost":
                return ""
            if t["kind"] == "not_entered":
                return ton_notes.cell(not_entered(["quintals"]))
            if t["kind"] == "zero_in_run_month":
                return ton_notes.cell(f"{names['quintals']}: {w('sum.is_zero')}")
            f = t[which]
            if not f["available"]:
                return ton_notes.cell(not_entered(f["missing"]))
            return _money(f["value"]) + (f" {t['billing_unit']}" if which == "units" else "")

        def standby(t):
            if t["kind"] != "standby_cost":
                return ""
            if t["standby_missing"]:
                return ton_notes.cell(not_entered(t["standby_missing"]))
            return f"{_money(t['standby_fixed'])} / {_money(t['standby_variable'])}"

        head = [w("sum.col_month"), w("sum.col_paddy"), w("sum.col_fixed_q"),
                w("sum.col_var_q"), w("sum.col_units_q"), w("sum.col_standby")]
        with_pct = any(t["pct_of_charge"] is not None for t in trows)
        if with_pct:
            head.append(w("sum.col_pct"))
        body = []
        for t in trows:
            row = [t["month"],
                   w("sum.not_entered") if t["quintals"] is None else fmt_qty(t["quintals"]),
                   fig(t, "fixed"), fig(t, "variable"), fig(t, "units"), standby(t)]
            if with_pct:
                row.append("" if t["pct_of_charge"] is None else f"{fmt_qty(t['pct_of_charge'])}%")
            body.append(row)
        ton = {"head": head, "rows": body}

    return {
        "lang": lang, "title": w("sum.title"),
        "prepared": f"{w('sum.prepared_on')}: {(prepared_on or date.today()).isoformat()}",
        "prepared_line": text.s("summary.prepared_line", lang),
        "synthetic": text.s("app.synthetic", lang) if any(b.synthetic for b in bills) else None,
        "print_label": w("sum.print"),
        "h": {k: w(f"sum.h_{k}") for k in ("periods", "checks", "groups", "season", "tariff",
                                            "tonnage")},
        "periods": periods, "checks": checks, "groups": grp,
        "season": season_lines, "season_limits": season_limits,
        "notes": check_notes.lines(),
        "sheet1": w("sum.sheet1"), "sheet2": w("sum.sheet2"), "h_limits": w("sum.h_limits"),
        "see_sheet2": text.s("summary.see_sheet2", lang),
        "tariff": tariff, "cannot": conclude.cannot_conclude(lang), "tonnage": ton,
    }


BODY_PT = 9          # body text is never smaller than this
SHEET_MM = (194, 281)  # printable width and height of an A4 sheet with 8 mm margins

CSS = """
@page { size: A4 portrait; margin: 8mm; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; color: #000; }
body { font-family: "Noto Sans Telugu", "Nirmala UI", "Gautami", "Kohinoor Telugu",
       "Telugu Sangam MN", system-ui, sans-serif; font-size: 9pt; line-height: 1.15; }
.sheet { width: 194mm; margin: 0 auto; }
.sheet + .sheet { break-before: page; page-break-before: always; }
h1 { font-size: 12pt; margin: 0; }
h2 { font-size: 9.5pt; margin: 1.6mm 0 0.6mm; border-bottom: 0.3mm solid #000; }
p { margin: 0.4mm 0; }
.head { display: flex; justify-content: space-between; align-items: baseline; gap: 4mm; }
.banner { border: 0.6mm solid #000; padding: 0.8mm 1.5mm; margin: 1mm 0; font-weight: bold;
          text-align: center; }
.foot { border-top: 0.3mm solid #000; margin-top: 2mm; padding-top: 0.8mm; font-weight: bold; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 0.2mm solid #000; padding: 0.15mm 0.7mm; text-align: left; vertical-align: top; }
th { font-weight: bold; }
td:first-child, table.months td { white-space: nowrap; }
table.months td.w { white-space: normal; }
table.months td.w span { white-space: nowrap; }
ul { margin: 0; padding-left: 4mm; }
li { margin: 0 0 0.3mm; break-inside: avoid; }
.two { column-count: 2; column-gap: 5mm; }
.note { font-style: italic; }
button { font: inherit; font-size: 10pt; padding: 1.5mm 3mm; margin: 2mm 0; border: 0.4mm solid #000;
         background: #fff; color: #000; cursor: pointer; }
@media screen { .sheet + .sheet { margin-top: 8mm; border-top: 0.3mm dashed #000; padding-top: 4mm; } }
@media print { .no-print { display: none; } }
"""


def _table(t: dict, cls: str = "") -> str:
    head = "".join(f"<th>{escape(str(c))}</th>" for c in t["head"])
    def cell(c):
        c = str(c)
        # a "fixed / variable" pair may break at the slash so the table never
        # grows wider than the sheet
        if " / " not in c:
            return f"<td>{escape(c)}</td>"
        a, b = c.split(" / ", 1)      # breaks only between the two figures
        return f'<td class="w"><span>{escape(a)} /</span> <span>{escape(b)}</span></td>'

    body = "".join("<tr>" + "".join(cell(c) for c in row) + "</tr>" for row in t["rows"])
    attr = f' class="{cls}"' if cls else ""
    return f"<table{attr}><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _lines(items: list) -> str:
    return "".join(f"<p>{escape(x)}</p>" for x in items)


def _list(items: list) -> str:
    return "<ul>" + "".join(f"<li>{escape(x)}</li>" for x in items) + "</ul>"


def render(d: dict) -> str:
    h, cc = d["h"], d["cannot"]

    def head(sheet_label):
        return (f'<div class="head"><h1>{escape(d["title"])}</h1>'
                f'<div>{escape(sheet_label)} · {escape(d["prepared"])}</div></div>')

    # ---- sheet 1: the figures ----
    one = [head(d["sheet1"]), f'<p>{escape(d["prepared_line"])}</p>']
    if d["synthetic"]:
        one.append(f'<div class="banner">{escape(d["synthetic"])}</div>')
    # One month-by-month table: the checks, and, only when the user ticked the box,
    # the paddy and per-quintal columns beside them.
    month_table = d["checks"]
    if d["tonnage"]:
        extra = {row[0]: row[1:] for row in d["tonnage"]["rows"]}
        month_table = {"head": d["checks"]["head"] + d["tonnage"]["head"][1:],
                       "rows": [row + extra[row[0]] for row in d["checks"]["rows"]]}
    one += [f"<h2>{escape(h['periods'])}</h2>", _lines(d["periods"]),
            f"<h2>{escape(h['checks'])}</h2>", _table(month_table, "months"), _lines(d["notes"]),
            f'<p class="note">{escape(d["checks"]["note"])}'
            + (f" {escape(h['tonnage'])}." if d["tonnage"] else "") + "</p>",
            f"<h2>{escape(h['groups'])}</h2>", _table(d["groups"]),
            f"<h2>{escape(h['season'])}</h2>", _lines(d["season"]),
            f'<p class="foot">{escape(d["see_sheet2"])}</p>']

    # ---- sheet 2: the basis ----
    two = [head(d["sheet2"])]
    if d["synthetic"]:
        two.append(f'<div class="banner">{escape(d["synthetic"])}</div>')
    two += [f"<h2>{escape(h['tariff'])}</h2>", _table(d["tariff"]),
            f'<p class="note">{escape(d["tariff"]["note"])}</p>']
    if d["season_limits"]:
        two += [f"<h2>{escape(d['h_limits'])}</h2>", _list(d["season_limits"])]
    two += [f"<h2>{escape(cc['title'])}</h2>", f'<div class="two">{_list(cc["items"])}</div>',
            f"<p><b>{escape(cc['closing'])}</b></p>"]

    button = (f'<div class="no-print"><button onclick="window.print()">'
              f'{escape(d["print_label"])}</button></div>')
    return (f'<!DOCTYPE html>\n<html lang="{d["lang"]}"><head><meta charset="utf-8">'
            f"<title>{escape(d['title'])}</title><style>{CSS}</style></head><body>{button}"
            f'<div class="sheet" id="sheet1">{"".join(one)}</div>'
            f'<div class="sheet" id="sheet2">{"".join(two)}</div></body></html>')


def summary_html(bills: list, lang: str = "te", **kw) -> str:
    return render(build(bills, lang, **kw))
