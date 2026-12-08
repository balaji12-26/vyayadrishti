"""Makes telugu_review.csv: every Telugu sentence, word and glossary entry with
its English version, for a native speaker on the team to review in one pass.

    python review_sheet.py          write telugu_review.csv from text.py
    python review_sheet.py --lock   after the review: record a fingerprint of the
                                    Telugu wording in telugu_reviewed.sha256. From
                                    then on a test fails if any Telugu string changes
                                    without the lock being renewed by the team.

The file opens in Excel, LibreOffice or Google Sheets (UTF-8 with a byte-order
mark so Telugu shows correctly). Words in {curly brackets} are filled by the
tool with numbers and names; they must stay exactly as they are, in the same
order as in the English.
"""
import csv
import hashlib
import sys
from pathlib import Path

import text

HERE = Path(__file__).parent
SHEET = HERE / "telugu_review.csv"
LOCK = HERE / "telugu_reviewed.sha256"
COLUMNS = ["Key", "Kind", "Where it appears", "Part of the page", "English", "Telugu",
           "Corrected Telugu (reviewer fills in)", "Reviewer note"]
KEY, EN, TE = COLUMNS.index("Key"), COLUMNS.index("English"), COLUMNS.index("Telugu")

# Where it appears: results, form, review table, summary, message (one or more).
AREA = {
    "bill": "results", "season": "results, summary", "group": "results",
    "recompute": "results", "tonnage": "results", "res": "results", "tbl": "results",
    "cannot": "results, summary", "app": "results, summary",
    "summary": "summary", "sum": "summary, results", "rule": "summary, results",
    "storage": "message", "msg": "message", "err": "message",
    "form": "form", "label": "form, review table", "review": "review table",
    "src": "review table", "what": "results", "field": "results, summary, message",
    "month": "results, summary", "group_label": "results, summary", "mode": "results",
    "tod": "results", "tonnage_what": "results", "glossary": "results",
}
AREA_BY_KEY = {
    "page.title": "form", "page.h_add": "form", "page.tab_csv": "form", "page.tab_form": "form",
    "page.uploader": "form", "page.add_csv": "form", "page.load_sample": "form",
    "page.add_typed": "form", "page.h_review": "review table", "page.h_results": "results",
    "ui.language": "form", "ui.choose": "form, results", "ui.glossary_title": "results", "ui.term": "results",
    "ui.meaning": "results", "ui.include_tonnage": "results", "ui.delete_all": "review table",
    "ui.delete_yes": "message", "ui.cancel": "message", "tonnage.privacy": "form, review table, results",
    "storage.note": "form",
}
PART = {
    "bill": "Each bill explained",
    "season": "Seasonal declaration",
    "group": "Standby months and run months",
    "recompute": "Printed charges beside our reading of the tariff",
    "tonnage": "Electricity cost per quintal of paddy milled",
    "cannot": "What this tool cannot conclude",
    "app": "Synthetic-data banner",
    "summary": "Printable summary: sentence",
    "sum": "Printable summary and results tables: heading, column header or cell word",
    "rule": "Tariff values table: name of a rule",
    "storage": "Saving on this computer",
    "msg": "Message shown after an action",
    "err": "Reason a bill or a season cannot be used",
    "form": "Type-a-bill form: note",
    "label": "Field label in the form and the review table",
    "review": "Review table: heading, note or button",
    "src": "Review table: where a value came from",
    "res": "Results: heading, note or input label",
    "tbl": "Results tables: column header or cell word",
    "page": "Page heading, tab or button",
    "ui": "Label or button on the page",
    "what": "Name of a check, inside a 'not available' sentence",
    "field": "Short name of a bill field, inside a sentence or a 'not entered' list",
    "month": "Month name",
    "group_label": "Standby / run label",
    "mode": "Billing rules, inside a recompute sentence",
    "tod": "Time-of-day period",
    "tonnage_what": "Name of a per-quintal figure",
    "glossary": "What the terms mean",
}


def area(key: str) -> str:
    return AREA_BY_KEY.get(key) or AREA[key.split(".")[0]]


def rows() -> list:
    out = []
    for kind, store in (("sentence", text.SENTENCES), ("word or label", text.WORDS)):
        for key, v in store.items():
            out.append([key, kind, area(key), PART[key.split(".")[0]], v["en"], v["te"], "", ""])
    for i, g in enumerate(text.GLOSSARY, 1):
        for part in ("term", "meaning"):
            out.append([f"glossary.{i}.{part}", f"glossary {part}", area("glossary"),
                        PART["glossary"], g[part]["en"], g[part]["te"], "", ""])
    return out


def telugu_fingerprint() -> str:
    joined = "\n".join(f"{r[KEY]}\t{r[TE]}" for r in rows())
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def write_sheet(path: Path = SHEET) -> int:
    data = rows()
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerows(data)
    return len(data)


if __name__ == "__main__":
    if "--lock" in sys.argv:
        LOCK.write_text(telugu_fingerprint() + "\n", encoding="utf-8")
        print(f"Telugu wording locked: {LOCK.name}")
    else:
        print(f"{write_sheet()} entries written to {SHEET.name}")
