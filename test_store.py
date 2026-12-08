"""Local storage in SQLite."""
import sqlite3
from pathlib import Path

import entry as en
import store

HERE = Path(__file__).parent
BILL = dict(month="2026-07", days="31", conn="LT", contracted="75", recorded="5", units="300",
            billing_unit="kWh", fixed_chg="987654.25", total="7653", quintals="424242",
            synthetic="True")


def test_file_is_in_the_project_folder_and_ignored_by_git():
    assert store.DEFAULT_PATH == HERE / "vyayadrishti.db"
    from fnmatch import fnmatch
    patterns = [line.strip() for line in (HERE / ".gitignore").read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")]
    for name in ("vyayadrishti.db", "vyayadrishti.db-journal", "vyayadrishti.db-wal"):
        assert any(fnmatch(name, p) for p in patterns), name


def test_tests_never_touch_the_real_file(tmp_path):
    assert store.db_path() == tmp_path / "bills.db" != store.DEFAULT_PATH


def test_fields_and_sources_round_trip():
    typed = en.make_entry(BILL, "typed")
    csv = en.set_field(en.make_entry(dict(BILL, month="2026-08"), "CSV"), "units", "350")
    assert store.save_all([typed, csv]) == 2 and store.count() == 2
    a, b = store.load_all()
    assert a["values"]["fixed_chg"] == "987654.25" and a["sources"]["fixed_chg"] == "typed"
    assert b["sources"]["month"] == "CSV"
    assert (b["values"]["units"], b["sources"]["units"]) == ("350", "typed")   # an edit stays typed
    assert a["values"]["mf"] == "" and a["sources"]["mf"] is None             # blanks stay blank
    assert set(a["values"]) == set(en.FIELD_ORDER)


def test_extracted_source_is_kept():
    store.save_all([en.make_entry(BILL, "extracted")])
    assert store.load_all()[0]["sources"]["units"] == "extracted"


def test_synthetic_flag_is_kept():
    store.save_all([en.make_entry(BILL, "CSV")])
    assert store.load_all()[0]["values"]["synthetic"] == "True"


def test_tonnage_is_never_written_to_the_file():
    store.save_all([en.make_entry(BILL, "typed")])
    loaded = store.load_all()[0]
    assert loaded["values"]["quintals"] == "" and loaded["sources"]["quintals"] is None
    assert b"424242" not in store.db_path().read_bytes()
    con = sqlite3.connect(store.db_path())
    assert con.execute("SELECT COUNT(*) FROM bill_fields WHERE field = 'quintals'").fetchone()[0] == 0
    con.close()


def test_there_is_nowhere_to_store_a_milling_charge():
    con = sqlite3.connect(store.db_path())
    store.save_all([])
    cols = {r[1] for t in ("bills", "bill_fields") for r in con.execute(f"PRAGMA table_info({t})")}
    con.close()
    assert cols == {"id", "position", "bill_id", "field", "value", "source"}
    assert "milling_charge" not in en.FIELD_ORDER


def test_saving_replaces_what_was_saved_and_keeps_the_order():
    store.save_all([en.make_entry(dict(BILL, month=m), "typed") for m in ("2026-09", "2026-07")])
    store.save_all([en.make_entry(dict(BILL, month="2026-12"), "typed")])
    assert [e["values"]["month"] for e in store.load_all()] == ["2026-12"]
    store.save_all([en.make_entry(dict(BILL, month=m), "typed") for m in ("2026-09", "2026-07")])
    assert [e["values"]["month"] for e in store.load_all()] == ["2026-09", "2026-07"]


def test_loaded_bills_carry_no_confirmation():
    e = en.make_entry(BILL, "typed")
    store.save_all([e])
    loaded = store.load_all()
    assert set(loaded[0]) == {"values", "sources"}
    assert en.confirmed_bills(loaded, None) is None
    assert en.confirmed_bills(loaded, en.fingerprint([e])) is None    # tonnage differs: not the same entries


def test_nothing_is_saved_means_nothing_loads():
    assert store.load_all() == [] and store.count() == 0
    assert not store.db_path().exists()            # reading does not even create the file


def test_delete_all_removes_every_row():
    store.save_all([en.make_entry(BILL, "typed"), en.make_entry(BILL, "CSV")])
    store.delete_all()
    assert store.count() == 0 and store.load_all() == []
    con = sqlite3.connect(store.db_path())
    assert con.execute("SELECT COUNT(*) FROM bill_fields").fetchone()[0] == 0
    con.close()


def test_nothing_remains_readable_in_the_file_after_delete_all():
    entries = [en.make_entry(dict(BILL, month=f"2026-{m:02d}", fixed_chg=f"98765{m}.25"), "typed")
               for m in range(1, 13)]
    store.save_all(entries)
    before = store.db_path().read_bytes()
    assert b"987654.25" in before and b"2026-07" in before and b"typed" in before
    store.delete_all()
    after = store.db_path().read_bytes()
    for marker in (b"98765", b"2026-", b"typed", b"kWh", b"7653", b"fixed_chg"):
        assert marker not in after
    leftovers = [p.name for p in store.db_path().parent.iterdir() if p != store.db_path()]
    assert leftovers == []                         # no journal or log file beside it


def test_delete_all_reclaims_the_space():
    store.save_all([])
    empty = store.db_path().stat().st_size
    store.save_all([en.make_entry(dict(BILL, month=f"20{y}-{m:02d}"), "typed")
                    for y in range(10, 40) for m in range(1, 13)])
    assert store.db_path().stat().st_size > 4 * empty
    store.delete_all()
    assert store.db_path().stat().st_size == empty


def test_an_edited_value_does_not_linger_in_the_file():
    e = en.make_entry(BILL, "typed")
    store.save_all([e])
    store.save_all([en.set_field(e, "fixed_chg", "5625")])
    assert b"987654.25" not in store.db_path().read_bytes()
