"""Step 11: the 'what this tool cannot conclude' panel.

Shown on every results page and on the printable summary. The sentences are
fixed templates in text.py; the only values filled in come from the tariff
config (the LT scope limit, the tariff year, and how many tariff values are
still unverified).
"""
import text
from engine import TARIFF_YEAR, fmt_qty, tariff_table, tv


def cannot_conclude(lang: str = "te") -> dict:
    table = tariff_table()
    values = dict(max_s=fmt_qty(tv("LT", "max_contracted")), fy=TARIFF_YEAR["label"],
                  unverified=sum(not r["verified"] for r in table), total=len(table))
    return {
        "title": text.s("cannot.title", lang),
        "items": [t.format(**values) for t in text.numbered("cannot.item")[lang]],
        "closing": text.s("cannot.closing", lang),
    }
