"""The VyayaDrishti page. Every word the user sees comes from text.py, in the
language chosen at the top; nothing user-visible is written in this file."""
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import conclude
import entry as en
import recompute as rcm
import runs
import season as sn
import store
import summary
import text
import tonnage as tn
from display import (checks_table, groups_table, plan_table, plan_totals, recompute_table,
                     seasonal_table, tonnage_table)
from engine import (TOLERANCE, BillError, analyse, explain, fmt_qty, short_run_threshold,
                    tariff_display, tv)

SAMPLE = Path(__file__).with_name("sample_bills.csv")
CHOICES = {"conn": ["LT", "HT11"], "billing_unit": ["kWh", "kVAh"],
           "declared_off": ["False", "True"], "synthetic": ["False", "True"]}

st.set_page_config(page_title=text.w("page.title", "te"), layout="wide")


def both(key, **values):
    """A label or notice shown in Telugu and English together."""
    return f"{text.t(key, 'te', **values)} / {text.t(key, 'en', **values)}"


lang = st.radio(both("ui.language"), ["te", "en"], horizontal=True, key="lang")


def t(key, **values):
    """Any wording, in the language chosen on screen."""
    return text.t(key, lang, **values)


st.title(t("page.title"))


def show_cannot_conclude(language):
    """The panel that goes on every page that shows results."""
    cc = conclude.cannot_conclude(language)
    with st.container(border=True):
        st.markdown(f"**{cc['title']}**")
        for item in cc["items"]:
            st.markdown(f"- {item}")
        st.markdown(cc["closing"])


def note_in_both_languages(key):
    """Notices about where data is kept are always shown in Telugu and English."""
    st.caption(text.s(key, "te"))
    st.caption(text.s(key, "en"))


ss = st.session_state
ss.setdefault("entries", [])      # bills as entered; nothing calculated from these
ss.setdefault("next_id", 1)
ss.setdefault("confirmed", None)  # fingerprint of the entries the user confirmed


def add_entries(entries):
    for e in entries:
        ss.entries.append(dict(e, id=ss.next_id, ver=0))
        ss.next_id += 1


def add_csv(source):
    try:
        raw = pd.read_csv(source, dtype=str, keep_default_na=False)
    except Exception as e:   # unreadable file: say so, do not crash
        st.error(t("msg.csv_unreadable", detail=e))
        return
    entries, errors = en.entries_from_records(raw.to_dict("records"), "CSV", lang)
    for e in errors:
        st.error(t("msg.csv_not_loaded", reason=e))
    if not errors and not entries:
        st.error(t("msg.csv_empty"))
    add_entries(entries)


def persist():
    """Save the bills on this computer whenever they have changed. Tonnage is blanked
    by the store; the milling charge is never part of a bill."""
    fp = en.fingerprint([en.storable(e) for e in ss.entries])
    if fp != ss.get("saved_fp"):
        store.save_all(ss.entries)
        ss.saved_fp = fp


# Bills saved on this computer come back into the review table, unconfirmed.
if "loaded_from_disk" not in ss:
    ss.loaded_from_disk = True
    saved = store.load_all()
    add_entries(saved)
    ss.loaded_count = len(saved)
    ss.saved_fp = en.fingerprint([en.storable(e) for e in ss.entries])

# --- 1. Add bills -----------------------------------------------------------
st.header(t("page.h_add"))
note_in_both_languages("storage.note")
tab_csv, tab_form = st.tabs([t("page.tab_csv"), t("page.tab_form")])

with tab_csv:
    f = st.file_uploader(t("page.uploader"), type="csv")
    if st.button(t("page.add_csv"), key="add_csv", disabled=f is None):
        add_csv(f)
    if st.button(t("page.load_sample"), key="load_sample"):
        add_csv(SAMPLE)

with tab_form:
    st.caption(t("form.copy_note"))
    st.caption(t("form.paddy_optional"))
    note_in_both_languages("tonnage.privacy")
    field_labels = en.labels(lang)
    with st.form("manual", clear_on_submit=True):
        cols, typed = st.columns(3), {}
        for i, k in enumerate(en.FIELD_ORDER):
            label = field_labels[k] + (" *" if k in en.REQUIRED_FIELDS else "")
            with cols[i % 3]:
                if k in CHOICES:
                    typed[k] = st.selectbox(label, CHOICES[k], index=None, key=f"form_{k}",
                                            placeholder=t("ui.choose"))
                else:
                    typed[k] = st.text_input(label, key=f"form_{k}")
        if st.form_submit_button(t("page.add_typed"), key="add_typed"):
            if not any(en.clean(v) for v in typed.values()):
                st.error(t("msg.nothing_typed"))
            else:
                add_entries([en.make_entry(typed, "typed")])

# --- 2. Review and confirm --------------------------------------------------
st.header(t("page.h_review"))
if ss.get("deleted_message") and not ss.entries:
    st.success(f"{text.s('storage.deleted', 'te')}  \n{text.s('storage.deleted', 'en')}")
elif ss.entries:
    ss.deleted_message = False
if ss.get("loaded_count") and ss.entries and ss.confirmed is None:
    st.info(t("storage.loaded", n=ss.loaded_count))
if not ss.entries:
    st.info(t("msg.no_bills"))
else:
    st.caption(t("review.source_note"))
    note_in_both_languages("tonnage.privacy")
    col_field, col_value, col_source = en.review_columns(lang)
    all_checked, any_problem, changed = True, False, False
    for n, e in enumerate(ss.entries, start=1):
        title = t("review.bill_title", n=n,
                  month=e["values"]["month"] or t("review.month_missing"))
        with st.expander(title, expanded=True):
            shown = st.data_editor(
                pd.DataFrame(en.review_rows(e, lang)), key=f"rev_{e['id']}_{e['ver']}_{lang}",
                disabled=[col_field, col_source], hide_index=True, width="stretch",
                height=35 * (len(en.FIELD_ORDER) + 1) + 3,   # every field visible, no inner scroll
                column_config={col_value: st.column_config.TextColumn(col_value)})
            for k, new in zip(en.FIELD_ORDER, shown[col_value]):
                updated = en.set_field(e, k, new)
                if updated is not e:
                    e.update(updated)
                    changed = True
            if changed:
                e["ver"] += 1   # fresh table and a fresh, unticked confirmation box
                break
            for p in en.problems(e, lang):
                any_problem = True
                st.error(t("msg.bill_problem", reason=p))
            if not st.checkbox(t("review.checked"), key=f"chk_{e['id']}_{e['ver']}"):
                all_checked = False
            blank = en.blank_charge_lines(e)
            if blank:
                st.caption(t("review.blank_lines",
                             fields=", ".join(field_labels[k] for k in blank)))
                if st.button(t("review.zero_button"), key=f"zero_{e['id']}"):
                    e.update(en.zero_blank_charges(e))
                    e["ver"] += 1   # table refreshes; the bill must be ticked again
                    st.rerun()
            if st.button(t("review.remove"), key=f"rm_{e['id']}"):
                ss.entries = [x for x in ss.entries if x["id"] != e["id"]]
                st.rerun()
    if changed:
        st.rerun()

    if st.button(t("review.confirm"), key="confirm", type="primary",
                 disabled=any_problem or not all_checked):
        ss.confirmed = en.fingerprint(ss.entries)

# Delete everything saved on this computer: asks first, then says it is done.
if st.button(both("ui.delete_all"), key="delete_all"):
    ss.ask_delete = True
if ss.get("ask_delete"):
    st.warning(f"{text.s('storage.confirm_delete', 'te')}  \n"
               f"{text.s('storage.confirm_delete', 'en')}")
    d1, d2 = st.columns(2)
    with d1:
        if st.button(both("ui.delete_yes"), key="delete_yes"):
            store.delete_all()
            ss.entries, ss.confirmed, ss.ask_delete = [], None, False
            ss.loaded_count = 0
            ss.saved_fp = en.fingerprint([])
            ss.deleted_message = True
            st.rerun()
    with d2:
        if st.button(both("ui.cancel"), key="delete_cancel"):
            ss.ask_delete = False
            st.rerun()

persist()

# --- 3. Results (only for confirmed entries) ---------------------------------
st.header(t("page.h_results"))
bills = en.confirmed_bills(ss.entries, ss.confirmed)
if bills is None:
    st.info(t("msg.nothing_calculated"))
else:
    show_cannot_conclude(lang)

    if any(b.synthetic for b in bills):
        st.warning(t("app.synthetic"))

    with st.expander(t("res.sr_setting")):
        st.caption(t("res.sr_note"))
        sr_pct = st.number_input(t("res.sr_input"), min_value=0.0, max_value=100.0,
                                 value=short_run_threshold() * 100, step=1.0, key="sr_pct")
    lf_limit = sr_pct / 100

    rows = analyse(bills, lf_limit)

    st.subheader(t("sum.h_checks"))
    st.caption(t("res.checks_note", tol_s=fmt_qty(TOLERANCE)))
    st.dataframe(pd.DataFrame(checks_table(rows, lang)), hide_index=True)

    st.subheader(t("res.h_recompute"))
    st.caption(t("res.recompute_note", tol=TOLERANCE))
    recs = [rcm.recompute(b) for b in bills]
    st.dataframe(pd.DataFrame(recompute_table(recs, lang)), hide_index=True)

    st.subheader(t("sum.h_groups"))
    floors = sorted({f"{fmt_qty(tv(b.conn, 'floor_off') * 100)}%" for b in bills})
    st.caption(t("res.groups_note", floors=" / ".join(floors), sr_s=fmt_qty(sr_pct)))
    groups = runs.group_totals(rows)
    st.dataframe(pd.DataFrame(groups_table(groups, lang)), hide_index=True)
    for line in runs.explain_groups(groups, lang):
        st.write(line)

    # --- Optional tonnage: electricity cost per quintal of paddy milled ---
    st.subheader(t("res.h_tonnage"))
    st.caption(t("res.tonnage_note"))
    note_in_both_languages("tonnage.privacy")
    charge = st.number_input(t("res.milling_input"), min_value=0.0, value=None, step=1.0,
                             key="milling_charge")
    trows = tn.tonnage_rows(rows, charge)
    st.dataframe(pd.DataFrame(tonnage_table(trows, lang)), hide_index=True)
    for line in tn.explain_tonnage(trows, lang):
        st.write(line)
    points = [p for p in tn.trend(trows) if p["fixed"] is not None or p["variable"] is not None]
    if len(points) >= 2:
        st.caption(t("res.trend_note"))
        st.line_chart(pd.DataFrame(points).set_index("month")[["fixed", "variable"]].rename(
            columns={"fixed": t("sum.col_fixed_q"), "variable": t("sum.col_var_q")}))
    else:
        st.caption(t("res.trend_wait"))
    st.caption(t("res.unusual_note"))
    for line in tn.explain_unusual(tn.unusual(trows), lang):
        st.write(line)
    st.checkbox(both("ui.include_tonnage"), value=False, key="include_tonnage")

    st.subheader(t("res.h_both"))
    st.caption(t("res.both_note"))
    st.bar_chart(pd.DataFrame(rows).set_index("month")[["normal", "off"]].rename(
        columns={"normal": t("res.chart_normal"), "off": t("res.chart_off")}), stack=False)
    st.dataframe(pd.DataFrame(seasonal_table(rows, lang)), hide_index=True)

    # --- Seasonal declaration: the owner chooses, the tool shows the arithmetic ---
    st.subheader(t("res.h_season"))
    lo = sn.min_season_months()
    st.caption(t("res.season_note", lo=lo))
    c1, c2 = st.columns(2)
    with c1:
        start = st.selectbox(t("res.season_start"), list(range(1, 13)), index=None,
                             format_func=lambda m: sn.MONTH_NAMES[lang][m - 1],
                             key="season_start", placeholder=t("ui.choose"))
    with c2:
        length = st.selectbox(t("res.season_len"), list(range(lo, 13)), index=None,
                              key="season_len", placeholder=t("ui.choose"))
    plan = None
    if start is None or length is None:
        st.info(t("msg.choose_season"))
    else:
        try:
            plan = sn.season_plan(bills, start, length, lf_limit)
        except BillError as e:
            st.error(t("msg.season_error", reason=e.text(lang)))
        if plan:
            if plan["partial"]:
                st.warning(sn.explain_plan(plan, lang)[0])
            st.dataframe(pd.DataFrame(plan_totals(plan, lang)), hide_index=True)
            for line in sn.explain_plan(plan, lang)[1 if plan["partial"] else 0:]:
                st.write(line)
            st.dataframe(pd.DataFrame(plan_table(plan, lang)), hide_index=True)
            st.markdown(f"**{t('sum.h_limits')}**")
            for line in sn.limits(lang):
                st.markdown(f"- {line}")

    st.subheader(t("res.h_each"))
    for r, rc in zip(rows, recs):
        with st.expander(r["month"]):
            for line in explain(r, lang):
                st.write(line)
            for line in rcm.explain_recompute(rc, lang):
                st.write(line)

    # --- Printable summary ---
    st.subheader(t("res.h_summary"))
    st.caption(t("res.summary_note"))
    page = summary.summary_html(
        bills, lang, plan=plan, include_tonnage=ss.get("include_tonnage", False),
        milling_charge=charge, lf_limit=lf_limit)
    st.download_button(t("res.download"), page.encode("utf-8"),
                       file_name="vyayadrishti_summary.html", mime="text/html",
                       key="download_summary")
    with st.expander(t("res.show_summary"), expanded=False):
        components.html(page, height=1150, scrolling=True)

with st.expander(both("ui.glossary_title")):
    st.dataframe(pd.DataFrame(
        [{text.w("ui.term", "te"): g["term"]["te"], text.w("ui.meaning", "te"): g["meaning"]["te"],
          text.w("ui.term", "en"): g["term"]["en"], text.w("ui.meaning", "en"): g["meaning"]["en"]}
         for g in text.GLOSSARY]),
        hide_index=True)

with st.expander(t("res.h_tariff")):
    st.dataframe(pd.DataFrame(tariff_display(lang)), hide_index=True)
