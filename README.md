# VyayaDrishti (Cost Vision)

A Telugu-first electricity bill check-up for small rice mills in Andhra Pradesh.
The owner enters a year of bills and confirms every field. The tool then shows
the arithmetic. It is decision support for the owner, built as a prototype for
INNOVISION AP 2026.

## Status

- **Tested on synthetic bills only.** The sample file `sample_bills.csv` is made
  up for demonstration. No real mill's bills have been run through the tool yet.
- **Tariff values are not yet verified.** They come from our reading of the APERC
  Retail Supply Tariff Order for FY 2026-27. Every value in the config carries
  its source page and a `verified: False` flag until a team member has checked
  it against the order. Some source pages are still not recorded; the app shows
  these as "page not recorded".
- **Bill-photo reading is planned and not built.** `extract.py` is an untested
  draft that is not wired into the app, and its packages are not in
  `requirements.txt`.
- **The tool does not declare billing errors, promise savings or give electrical
  advice.** A difference between a printed charge and our figure means only that
  the bill does not match our reading of the tariff.
- The Telugu wording is a draft and has not yet been reviewed by a native
  speaker. `telugu_review.csv` lists every Telugu string beside its English
  version for that review.

## What it does

1. **Bill entry.** Type a bill or upload a CSV. Every field goes to a review
   table that shows where each value came from. Nothing is calculated until the
   owner confirms.
2. **Checks on each bill.** Meter readings times the multiplying factor against
   billed units; charge lines against the printed total; power factor when kWh
   and kVAh are both entered.
3. **Printed charges beside our reading of the tariff.** Fixed and energy
   charges are recomputed from the tariff config, with the working shown.
4. **Standby and run months.** Totals are kept apart, so the fixed charge paid
   in idle months is visible on its own.
5. **Seasonal comparison.** The owner chooses a season. The tool bills those
   months under normal rules and the others under off-season rules, shows both
   yearly totals, and marks off-season months that come out higher. It does not
   pick or suggest a season.
6. **Cost per quintal (optional).** If the owner enters paddy milled, the tool
   shows fixed and variable electricity cost per quintal.
7. **Printable summary.** Two sheets: the figures, and the basis (tariff values
   used and what the tool cannot conclude).

A missing input is shown as "not available" with the field named. It is never
filled with a default or an estimate.

Every calculation is a fixed Python function with unit tests. Every sentence
shown to the user is a template in `text.py` filled with computed values. No
language model writes or fills any number or sentence when the app runs.

## Scope

- Covered: LT industrial connections up to 75 kW, and HT at 11 kV.
- Not modelled: LT above 75 kW, time-of-day rates, customer charge,
  excess-energy multipliers, and any minimum energy charge in the off-season.
- Electricity duty, FPPCA, true-up and other levies are read from the bill and
  never computed.

## Privacy

- Bills are saved only on the user's computer, in a local SQLite file
  (`vyayadrishti.db`, ignored by git). Nothing is sent anywhere, and the app
  listens on `127.0.0.1` only.
- The tool holds no consumer number, name or address. A CSV carrying such
  columns is refused.
- Paddy milled and the milling charge are kept in the browser session only and
  are never saved.
- "Delete all saved bills" removes every row and overwrites the freed space.

## Install

Python 3.9 or newer.

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

## Run the app

```bash
.venv/bin/streamlit run app.py
```

The app opens at `http://127.0.0.1:8501`. Use "Load the synthetic sample file"
to try it without any bills of your own. The page starts in Telugu; switch to
English with the language control at the top.

## Run the tests

```bash
.venv/bin/python -m pytest
```

The tests use their own temporary storage file and never touch saved bills.
Four tests print the summary with headless Google Chrome to check that it fits
on two sheets; they are skipped if Chrome is not installed.

## Files

| File | What it holds |
|---|---|
| `app.py` | The Streamlit page |
| `engine.py` | Tariff config and the calculation rules |
| `entry.py` | Bill entry, review table and confirmation |
| `season.py` | Seasonal comparison for a season the owner chooses |
| `runs.py` | Standby and run month totals |
| `recompute.py` | Printed charges beside our reading of the tariff |
| `tonnage.py` | Cost and units per quintal |
| `conclude.py` | The "what this tool cannot conclude" panel |
| `summary.py` | The printable two-sheet summary |
| `store.py` | Local SQLite storage |
| `display.py` | Tables for the results page |
| `text.py` | Every sentence and label, Telugu and English side by side |
| `review_sheet.py` | Writes `telugu_review.csv` for the Telugu review |
| `sample_bills.csv` | Synthetic sample bills |
| `extract.py` | Untested draft for bill-photo reading; not used by the app |
| `test_*.py`, `conftest.py` | Tests |
