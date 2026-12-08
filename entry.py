"""Bill entry and review, kept free of Streamlit so it can be unit-tested.

An entry is one bill as entered, before anything is calculated:
    {"values":  {field: text as entered, "" when not entered},
     "sources": {field: "typed" | "CSV" | "extracted" | None}}
Values stay as text until the user confirms; only then are they turned into
a Bill. Nothing here computes a charge.
"""
from dataclasses import fields

import text

from engine import CHARGE_LINES, Bill, BillError, bill_from_record

SOURCES = ("typed", "CSV", "extracted")
FIELD_ORDER = [f.name for f in fields(Bill)]
REQUIRED_FIELDS = ["month", "days", "conn", "contracted", "recorded", "units", "billing_unit"]


def labels(lang: str = "en") -> dict:
    """What each field is called in the form and the review table. The CSV column
    names (FIELD_ORDER) stay in English; these labels are in the chosen language."""
    return {k: text.w(f"label.{k}", lang) for k in FIELD_ORDER}


FIELD_LABELS = labels("en")
NOT_ENTERED = text.w("src.not_entered", "en")


# Kept in the browser session only: never written to disk, and left out of the
# printable summary unless the user ticks the box to include it.
SESSION_ONLY_FIELDS = ["quintals"]


def storable(entry: dict) -> dict:
    """The entry as it may be written to disk: session-only fields blanked."""
    return {"values": {k: ("" if k in SESSION_ONLY_FIELDS else v)
                       for k, v in entry["values"].items()},
            "sources": {k: (None if k in SESSION_ONLY_FIELDS else v)
                        for k, v in entry["sources"].items()}}


def clean(v) -> str:
    """Text exactly as entered, trimmed; '' for nothing entered."""
    if v is None or v != v:
        return ""
    return str(v).strip()


def make_entry(values: dict, source: str) -> dict:
    if source not in SOURCES:
        raise ValueError(f"Unknown source '{source}'. Use one of: {', '.join(SOURCES)}.")
    unknown = [str(k) for k in values if k not in FIELD_ORDER]
    if unknown:
        raise BillError("unknown_columns", columns=", ".join(unknown),
                        allowed=", ".join(FIELD_ORDER))
    vals = {k: clean(values.get(k)) for k in FIELD_ORDER}
    return {"values": vals, "sources": {k: (source if vals[k] else None) for k in FIELD_ORDER}}


def entries_from_records(records: list, source: str, lang: str = "en") -> tuple:
    """Rows from a CSV file (source 'CSV') or from bill-photo extraction
    (source 'extracted'). Returns (entries, errors). Fully empty rows are skipped.
    A file with unknown columns is refused whole, so nothing is half-loaded."""
    entries = []
    for rec in records:
        if all(not clean(v) for v in rec.values()):
            continue
        try:
            entries.append(make_entry(rec, source))
        except BillError as e:
            return [], [e.text(lang)]
    return entries, []


def set_field(entry: dict, field: str, value) -> dict:
    """A value changed in the review table becomes 'typed'; a cleared one, not entered."""
    if field not in FIELD_ORDER:
        raise KeyError(field)
    new = clean(value)
    if new == entry["values"][field]:
        return entry
    return {"values": dict(entry["values"], **{field: new}),
            "sources": dict(entry["sources"], **{field: "typed" if new else None})}


def review_columns(lang: str = "en") -> tuple:
    return tuple(text.w(f"review.col_{c}", lang) for c in ("field", "value", "source"))


def review_rows(entry: dict, lang: str = "en") -> list:
    """One row per field: what was entered and where it came from."""
    field, value, source = review_columns(lang)
    names = labels(lang)
    return [{field: names[k] + (" *" if k in REQUIRED_FIELDS else ""),
             value: entry["values"][k],
             source: text.w(f"src.{entry['sources'][k] or 'not_entered'}", lang)}
            for k in FIELD_ORDER]


def problems(entry: dict, lang: str = "en") -> list:
    """Why this entry cannot be used yet. Checks the entry only; computes no charge."""
    try:
        bill_from_record(entry["values"])
    except BillError as e:
        return [e.text(lang)]
    return []


def fingerprint(entries: list) -> tuple:
    """Changes whenever any value or source changes, or a bill is added or removed."""
    return tuple((tuple(e["values"][k] for k in FIELD_ORDER),
                  tuple(e["sources"][k] for k in FIELD_ORDER)) for e in entries)


def confirmed_bills(entries: list, confirmed) -> list:
    """Bills ready for calculation, or None. Bills are released only when the user
    has confirmed exactly the entries now on screen; any later edit withdraws it."""
    if not entries or confirmed != fingerprint(entries):
        return None
    if any(problems(e) for e in entries):
        return None
    return [bill_from_record(e["values"]) for e in entries]


# Lines a bill may simply not print. Fixed and energy charges are on every bill,
# so a blank there stays "not entered" and is never zero-filled.
ZERO_FILL_LINES = ["duty", "other_levies", "arrears", "late_fee", "adjustments"]
assert set(ZERO_FILL_LINES) < set(CHARGE_LINES)


def blank_charge_lines(entry: dict) -> list:
    return [k for k in ZERO_FILL_LINES if not entry["values"][k]]


def zero_blank_charges(entry: dict) -> dict:
    """The user's choice, per bill: charge lines not printed on this bill are 0.
    Each filled line is marked 'typed' so the choice stays visible. Lines that
    already hold a value, and the bill total, are never touched."""
    for k in blank_charge_lines(entry):
        entry = set_field(entry, k, "0")
    return entry
