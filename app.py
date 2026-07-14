"""
app.py – TML Paint Aging Report · Streamlit Application
Run with:  streamlit run app.py
"""

import datetime
import re
import pandas as pd
import streamlit as st

from report_process import (
    process_aging,
    extract_date_from_filename,
    MODEL_ORDER,
    BUCKET_ORDER,
    BUCKET_FILLS,
)

# ──────────────────────────────────────────────────────────────
#  Page configuration
# ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="TML Paint Aging Report",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────
#  Premium CSS
# ──────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ── Google Font ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* ── App background ── */
    .stApp {
        background: linear-gradient(135deg, #0f1b2d 0%, #112240 60%, #0a1628 100%);
        min-height: 100vh;
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #112240 0%, #0d1b35 100%);
        border-right: 1px solid rgba(100, 180, 255, 0.15);
    }
    [data-testid="stSidebar"] * { color: #cdd6f4 !important; }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #89b4fa !important;
        font-weight: 600;
    }
    [data-testid="stSidebar"] .stButton button {
        background: linear-gradient(135deg, #1e3a5f, #2563a8) !important;
        color: #fff !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
    }
    [data-testid="stSidebar"] .stButton button:hover {
        background: linear-gradient(135deg, #2563a8, #3b82f6) !important;
        box-shadow: 0 0 16px rgba(59,130,246,0.4) !important;
    }

    /* ── Main page title card ── */
    .hero-card {
        background: linear-gradient(135deg, rgba(30,58,95,0.9), rgba(37,99,168,0.6));
        border: 1px solid rgba(100,180,255,0.25);
        border-radius: 18px;
        padding: 2rem 2.5rem 1.5rem;
        margin-bottom: 1.5rem;
        backdrop-filter: blur(12px);
        box-shadow: 0 8px 40px rgba(0,0,0,0.4);
    }
    .hero-card h1 {
        color: #e2f0ff;
        font-size: 2.1rem;
        font-weight: 700;
        margin: 0 0 0.3rem;
    }
    .hero-card p {
        color: #94b8d8;
        font-size: 1.0rem;
        margin: 0;
    }

    /* ── Glass cards ── */
    .glass-card {
        background: rgba(17, 34, 64, 0.75);
        border: 1px solid rgba(100, 180, 255, 0.18);
        border-radius: 14px;
        padding: 1.4rem 1.6rem;
        backdrop-filter: blur(10px);
        box-shadow: 0 4px 24px rgba(0,0,0,0.3);
        margin-bottom: 1rem;
    }
    .glass-card h3 {
        color: #89b4fa;
        font-size: 1.05rem;
        font-weight: 600;
        margin: 0 0 0.7rem;
    }

    /* ── Metric cards ── */
    [data-testid="metric-container"] {
        background: rgba(17, 34, 64, 0.8) !important;
        border: 1px solid rgba(100,180,255,0.2) !important;
        border-radius: 12px !important;
        padding: 1rem 1.2rem !important;
        box-shadow: 0 4px 20px rgba(0,0,0,0.25) !important;
    }
    [data-testid="metric-container"] label {
        color: #94b8d8 !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
    }
    [data-testid="metric-container"] [data-testid="stMetricValue"] {
        color: #89b4fa !important;
        font-size: 1.8rem !important;
        font-weight: 700 !important;
    }

    /* ── Primary button ── */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #1e40af, #3b82f6, #1d4ed8) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        padding: 0.7rem 2rem !important;
        box-shadow: 0 4px 20px rgba(59,130,246,0.4) !important;
        transition: all 0.3s ease !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #1d4ed8, #60a5fa) !important;
        box-shadow: 0 6px 28px rgba(59,130,246,0.55) !important;
        transform: translateY(-1px) !important;
    }

    /* ── Download button ── */
    .stDownloadButton > button {
        background: linear-gradient(135deg, #065f46, #059669) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        padding: 0.7rem 2rem !important;
        box-shadow: 0 4px 20px rgba(16,185,129,0.35) !important;
        width: 100%;
    }
    .stDownloadButton > button:hover {
        box-shadow: 0 6px 28px rgba(16,185,129,0.5) !important;
        transform: translateY(-1px) !important;
    }

    /* ── File uploader ── */
    [data-testid="stFileUploaderDropzone"] {
        background: rgba(17, 34, 64, 0.6) !important;
        border: 2px dashed rgba(59, 130, 246, 0.5) !important;
        border-radius: 12px !important;
        color: #94b8d8 !important;
    }
    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: rgba(96, 165, 250, 0.8) !important;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(10, 22, 40, 0.6) !important;
        border-radius: 10px !important;
        padding: 4px !important;
        gap: 4px !important;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: #94b8d8 !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #1e3a5f, #2563a8) !important;
        color: #fff !important;
    }

    /* ── Dataframe ── */
    [data-testid="stDataFrame"] {
        border-radius: 10px !important;
        overflow: hidden !important;
    }

    /* ── Date input / select boxes ── */
    [data-testid="stDateInput"] input,
    .stSelectbox select,
    [data-baseweb="select"] {
        background: rgba(17, 34, 64, 0.8) !important;
        color: #cdd6f4 !important;
        border: 1px solid rgba(100, 180, 255, 0.25) !important;
        border-radius: 8px !important;
    }

    /* ── Info / success / warning boxes ── */
    .stInfo, .stSuccess, .stWarning, .stError {
        border-radius: 10px !important;
    }

    /* ── Spinner ── */
    .stSpinner > div { color: #60a5fa !important; }

    /* ── Holiday pill badge ── */
    .holiday-badge {
        display: inline-flex;
        align-items: center;
        background: rgba(30, 58, 95, 0.9);
        border: 1px solid rgba(100, 180, 255, 0.3);
        border-radius: 20px;
        padding: 4px 12px;
        margin: 3px 3px;
        font-size: 0.82rem;
        color: #89b4fa;
    }
    .section-label {
        color: #64748b;
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.4rem;
    }

    /* ── Summary table styling ── */
    .summary-table { width: 100%; border-collapse: collapse; }
    .summary-table th {
        background: #1e3a5f;
        color: #e2f0ff;
        padding: 8px 12px;
        font-size: 0.82rem;
        font-weight: 600;
        text-align: center;
        border: 1px solid rgba(100,180,255,0.2);
    }
    .summary-table th.model-col { text-align: left; }
    .summary-table td {
        padding: 7px 10px;
        font-size: 0.85rem;
        text-align: center;
        border: 1px solid rgba(100,180,255,0.12);
        color: #cdd6f4;
    }
    .summary-table td.model-name {
        text-align: left;
        font-weight: 500;
        color: #e2f0ff;
    }
    .summary-table tr:nth-child(even) td { background: rgba(17,34,64,0.6); }
    .summary-table tr:nth-child(odd) td  { background: rgba(10,22,40,0.4); }
    .summary-table tr.total-row td {
        background: rgba(37,99,168,0.35) !important;
        font-weight: 700;
        color: #89b4fa !important;
    }
    .summary-table tr.jblock-row td {
        background: rgba(17,34,64,0.3) !important;
        color: #64748b !important;
        font-style: italic;
    }
    .summary-section-title {
        color: #89b4fa;
        font-size: 1rem;
        font-weight: 600;
        margin: 1rem 0 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────────────────────
#  Session state initialisation
# ──────────────────────────────────────────────────────────────

if "holidays" not in st.session_state:
    st.session_state.holidays: list[datetime.date] = []

if "last_uploaded_name" not in st.session_state:
    st.session_state.last_uploaded_name = None

if "default_analysis_date" not in st.session_state:
    st.session_state.default_analysis_date = datetime.date.today()

# ──────────────────────────────────────────────────────────────
#  SIDEBAR  –  Holiday Manager
# ──────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📅 Holiday Manager")
    st.caption(
        "Add plant holidays here. These days are **excluded** from aging "
        "calculations. Since some Sundays are working days, manage manually."
    )
    st.divider()

    new_hol = st.date_input(
        "Select date",
        value=datetime.date.today(),
        key="hol_picker",
        label_visibility="collapsed",
    )

    if st.button("➕ Add Holiday", use_container_width=True):
        if new_hol not in st.session_state.holidays:
            st.session_state.holidays.append(new_hol)
            st.session_state.holidays.sort()
            st.success(f"Added {new_hol.strftime('%d %b %Y')}")
        else:
            st.warning("Already in the list.")

    st.divider()

    if st.session_state.holidays:
        st.markdown(f"**{len(st.session_state.holidays)} Holiday(s) set:**")
        to_remove = None
        for h in sorted(st.session_state.holidays):
            c1, c2 = st.columns([5, 1])
            c1.markdown(
                f"📌 **{h.strftime('%d %b %Y')}** "
                f"<span style='color:#64748b;font-size:0.8rem'>({h.strftime('%A')})</span>",
                unsafe_allow_html=True,
            )
            if c2.button("✕", key=f"rm_{h}"):
                to_remove = h
        if to_remove:
            st.session_state.holidays.remove(to_remove)
            st.rerun()
    else:
        st.info("No holidays added. All calendar days counted.")

    st.divider()
    st.caption("TML Paint Shop · Aging Report Tool · v1.0")
    st.caption("Created by: **Nikhil Waradkar**")


# ──────────────────────────────────────────────────────────────
#  MAIN PAGE
# ──────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="hero-card">
        <h1>🎨 TML Paint Aging Report</h1>
        <p>Upload the PPC Float Report to generate <strong>Paint &amp; WBS Aging Analysis</strong>
           with BIW→PT and PT→PBS breakdowns, by model and aging bucket.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Upload + Settings row ──────────────────────────────────────
up_col, cfg_col = st.columns([3, 2], gap="large")

with up_col:
    st.markdown('<p class="section-label">📁 Upload Float Report</p>', unsafe_allow_html=True)
    uploaded = st.file_uploader(
        "PPC Float Report",
        type=["xlsb", "xlsx", "xls", "csv"],
        help="Upload the PPC Float Report exported from SAP (CSV, XLSX, XLS, or XLSB).",
        label_visibility="collapsed",
    )
    if uploaded is not None and uploaded.name != st.session_state.last_uploaded_name:
        st.session_state.last_uploaded_name = uploaded.name
        parsed_date = extract_date_from_filename(uploaded.name)
        if parsed_date is not None:
            st.session_state.default_analysis_date = parsed_date
            st.rerun()

with cfg_col:
    st.markdown('<p class="section-label">📆 Analysis Date</p>', unsafe_allow_html=True)
    analysis_date = st.date_input(
        "Analysis Date",
        value=st.session_state.default_analysis_date,
        help="Aging is calculated from BIW LIFTING / PTCED date up to this date.",
        label_visibility="collapsed",
    )
    n_hols = len(st.session_state.holidays)
    if n_hols:
        st.info(f"🏖️ {n_hols} holiday(s) will be excluded from aging days.")
    else:
        st.caption("No holidays configured – all calendar days counted.")

# ── Generate button ────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
btn_col, _ = st.columns([2, 3])
with btn_col:
    generate = st.button(
        "🚀 Generate Aging Report",
        type="primary",
        use_container_width=True,
        disabled=(uploaded is None),
    )

if uploaded is None:
    st.info("👆 Please upload a PPC Float Report file to get started.")
    st.stop()

# ── Process on click ───────────────────────────────────────────
if generate:
    with st.spinner("⏳ Processing … please wait"):
        try:
            file_bytes = uploaded.read()
            excel_bytes, df_biw, df_pt, sum_biw, sum_pt, pbs_excel_bytes, df_pbs, sum_pbs, hold_excel_bytes, df_hold_cabs = process_aging(
                file_bytes,
                uploaded.name,
                analysis_date,
                st.session_state.holidays,
            )
            st.session_state.update(
                excel_bytes=excel_bytes,
                df_biw=df_biw,
                df_pt=df_pt,
                sum_biw=sum_biw,
                sum_pt=sum_pt,
                pbs_excel_bytes=pbs_excel_bytes,
                df_pbs=df_pbs,
                sum_pbs=sum_pbs,
                hold_excel_bytes=hold_excel_bytes,
                df_hold_cabs=df_hold_cabs,
                analysis_date=analysis_date,
            )
        except Exception as exc:
            st.error("❌ You have uploaded a wrong file! Please make sure to upload the correct raw PPC Float Report.")
            st.warning(f"**Error Details:** {exc}")
            with st.expander("Show detailed traceback"):
                st.exception(exc)
            st.stop()

# ── Show results if available ──────────────────────────────────
if "excel_bytes" not in st.session_state or "pbs_excel_bytes" not in st.session_state or "hold_excel_bytes" not in st.session_state:
    st.stop()

ad            = st.session_state["analysis_date"]
df_biw        = st.session_state["df_biw"]
df_pt         = st.session_state["df_pt"]
df_pbs        = st.session_state["df_pbs"]
df_hold_cabs  = st.session_state["df_hold_cabs"]
sum_biw       = st.session_state["sum_biw"]
sum_pt        = st.session_state["sum_pt"]
sum_pbs       = st.session_state["sum_pbs"]
ex_bytes      = st.session_state["excel_bytes"]
pbs_ex_bytes  = st.session_state["pbs_excel_bytes"]
hold_ex_bytes = st.session_state["hold_excel_bytes"]

st.success(
    f"✅ Reports generated for **{ad.strftime('%d %b %Y')}**  "
    f"— {len(df_biw)} in BIW→PT, {len(df_pt)} in PT→PBS, {len(df_pbs)} in PBS, {len(df_hold_cabs)} hold cabs."
)

# ── KPI metrics ───────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
m1, m2, m3, m4, m5, m6 = st.columns(6)
m1.metric("🔵 BIW → PT",     len(df_biw))
m2.metric("🟡 PT → PBS",     len(df_pt))
m3.metric("🟢 PBS",          len(df_pbs))
m4.metric("🔴 Hold Cabs",    len(df_hold_cabs))
m5.metric("📅 Analysis Date", ad.strftime("%d %b %Y"))
m6.metric("🏖️ Holidays Excl.", n_hols)

st.markdown("<br>", unsafe_allow_html=True)

# ── Download buttons ───────────────────────────────────────────
dl_col1, dl_col2, dl_col3 = st.columns(3, gap="medium")
with dl_col1:
    st.download_button(
        label="⬇️ Download Excel Report (BIW & PT)",
        data=ex_bytes,
        file_name=f"Paint_WBS_Ageing_Analysis_{ad.strftime('%d-%m-%Y')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
with dl_col2:
    st.download_button(
        label="⬇️ Download PBS Aging Report",
        data=pbs_ex_bytes,
        file_name=f"PBS_Ageing_Report_{ad.strftime('%d-%m-%Y')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
with dl_col3:
    st.download_button(
        label="⬇️ Download Hold Cab Report",
        data=hold_ex_bytes,
        file_name=f"Hold_Cab_Report_{ad.strftime('%d-%m-%Y')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

st.divider()


# ─────────────────────────────────────────────────────────────
#  Helper: render HTML summary table
# ─────────────────────────────────────────────────────────────
def _html_summary_table(pivot: dict, lift_label: str) -> str:
    bucket_display = {
        "More than 15 days": ">15d",
        "11 to 15 Days":     "11–15d",
        "8 to 10 Days":      "8–10d",
        "4 To 7 Days":       "4–7d",
        "2 to 3 Days":       "2–3d",
        "1 Day":             "1d",
    }
    header_cols = "".join(
        f'<th>{bucket_display[b]}</th>' for b in BUCKET_ORDER
    )
    html = f"""
    <table class="summary-table">
    <thead>
        <tr>
            <th class="model-col">Model</th>
            {header_cols}
            <th>Total</th>
        </tr>
    </thead>
    <tbody>
    """
    for model in MODEL_ORDER:
        row = pivot.get(model, {b: 0 for b in BUCKET_ORDER})
        cells = ""
        for b in BUCKET_ORDER:
            val = row.get(b, 0)
            cells += f"<td>{'–' if val == 0 else val}</td>"
        total = row.get("Total", 0)
        html += (
            f'<tr><td class="model-name">{model}</td>'
            f"{cells}"
            f"<td><strong>{total if total else '–'}</strong></td></tr>"
        )

    # Total row
    cells = ""
    grand = 0
    for b in BUCKET_ORDER:
        val = sum(pivot.get(m, {}).get(b, 0) for m in MODEL_ORDER)
        cells += f"<td>{val}</td>"
        grand += val
    html += (
        f'<tr class="total-row"><td class="model-name">{lift_label}</td>'
        f"{cells}<td>{grand}</td></tr>"
    )

    # J Block row
    empty_cells = "".join("<td>–</td>" for _ in BUCKET_ORDER)
    html += (
        f'<tr class="jblock-row"><td class="model-name">J Block</td>'
        f"{empty_cells}<td>0</td></tr>"
    )

    html += "</tbody></table>"
    return html


# ─────────────────────────────────────────────────────────────
#  Helper: colour-code aging column in dataframe display
# ─────────────────────────────────────────────────────────────
BUCKET_COLORS_HEX = {
    "1 Day":             "#e2efda",
    "2 to 3 Days":       "#fff2cc",
    "4 To 7 Days":       "#fce4d6",
    "8 to 10 Days":      "#f4cccc",
    "11 to 15 Days":     "#ea9999",
    "More than 15 days": "#c00000",
}
BUCKET_TEXT_WHITE = {"More than 15 days", "11 to 15 Days"}


def _style_aging(val):
    bg = BUCKET_COLORS_HEX.get(val, "transparent")
    color = "white" if val in BUCKET_TEXT_WHITE else "#333"
    return f"background-color:{bg}; color:{color}; font-weight:600; border-radius:6px; padding:2px 6px;"


# ─────────────────────────────────────────────────────────────
#  Tabs: Summary | BIW to PT | PT to PBS | PBS | Hold Cab Report
# ─────────────────────────────────────────────────────────────
tab_sum, tab_biw, tab_pt, tab_pbs, tab_hold = st.tabs(
    ["📊 Summary", "🔵 BIW to PT Detail", "🟡 PT to PBS Detail", "🟢 PBS Detail", "🔴 Hold Cab Report"]
)

# ── Tab 1: Summary ─────────────────────────────────────────
with tab_sum:
    st.markdown('<p class="summary-section-title">BIW to PT – Age Analysis</p>', unsafe_allow_html=True)
    st.markdown(_html_summary_table(sum_biw, "BIW to PT Lift"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown('<p class="summary-section-title">PT to PBS – Age Analysis</p>', unsafe_allow_html=True)
    st.markdown(_html_summary_table(sum_pt, "PT to PBS Lift"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown('<p class="summary-section-title">PBS – Age Analysis</p>', unsafe_allow_html=True)
    st.markdown(_html_summary_table(sum_pbs, "PBS Lift"), unsafe_allow_html=True)


# ── Tab 2: BIW to PT detail ────────────────────────────────
with tab_biw:
    if df_biw.empty:
        st.info("No vehicles currently in BIW to PT stage.")
    else:
        # Filters
        f1, f2, f3 = st.columns(3)
        models_biw   = ["All"] + sorted(df_biw["MODEL_NAME"].dropna().unique().tolist())
        buckets_biw  = ["All"] + [b for b in BUCKET_ORDER if b in df_biw["Ageing"].values]
        shops_biw    = ["All"] + sorted(df_biw["SHOP"].dropna().unique().tolist())

        sel_model_b  = f1.selectbox("Model",   models_biw,  key="biw_model")
        sel_bucket_b = f2.selectbox("Ageing",  buckets_biw, key="biw_bucket")
        sel_shop_b   = f3.selectbox("Shop",    shops_biw,   key="biw_shop")

        view = df_biw.copy()
        if sel_model_b  != "All": view = view[view["MODEL_NAME"] == sel_model_b]
        if sel_bucket_b != "All": view = view[view["Ageing"]     == sel_bucket_b]
        if sel_shop_b   != "All": view = view[view["SHOP"]       == sel_shop_b]

        disp_cols = {
            "SR NO":       "Sr No",
            "BIW NUMBER":  "BIW Number",
            "MODEL_NAME":  "Product",
            "COLOUR":      "Colour",
            "SHOP":        "Shop",
            "BIW LIFTING": "BIW Lifting",
            "aging_days":  "Days",
            "Ageing":      "Ageing",
        }
        available = [c for c in disp_cols if c in view.columns]
        view_disp = view[available].rename(columns=disp_cols)

        st.caption(f"Showing {len(view_disp)} of {len(df_biw)} records")

        styled = view_disp.style.map(
            _style_aging, subset=["Ageing"]
        )
        st.dataframe(styled, use_container_width=True, hide_index=True, height=500)


# ── Tab 3: PT to PBS detail ────────────────────────────────
with tab_pt:
    if df_pt.empty:
        st.info("No vehicles currently in PT to PBS stage.")
    else:
        f1, f2, f3 = st.columns(3)
        models_pt   = ["All"] + sorted(df_pt["MODEL_NAME"].dropna().unique().tolist())
        buckets_pt  = ["All"] + [b for b in BUCKET_ORDER if b in df_pt["Ageing"].values]
        shops_pt    = ["All"] + sorted(df_pt["SHOP"].dropna().unique().tolist())

        sel_model_p  = f1.selectbox("Model",  models_pt,  key="pt_model")
        sel_bucket_p = f2.selectbox("Ageing", buckets_pt, key="pt_bucket")
        sel_shop_p   = f3.selectbox("Shop",   shops_pt,   key="pt_shop")

        view = df_pt.copy()
        if sel_model_p  != "All": view = view[view["MODEL_NAME"] == sel_model_p]
        if sel_bucket_p != "All": view = view[view["Ageing"]     == sel_bucket_p]
        if sel_shop_p   != "All": view = view[view["SHOP"]       == sel_shop_p]

        disp_cols = {
            "SR NO":      "Sr No",
            "BIW NUMBER": "BIW Number",
            "MODEL_NAME": "Product",
            "COLOUR":     "Colour",
            "SHOP":       "Shop",
            "PTCED":      "PT Ced",
            "aging_days": "Days",
            "Ageing":     "Ageing",
        }
        available = [c for c in disp_cols if c in view.columns]
        view_disp = view[available].rename(columns=disp_cols)

        st.caption(f"Showing {len(view_disp)} of {len(df_pt)} records")

        styled = view_disp.style.map(
            _style_aging, subset=["Ageing"]
        )
        st.dataframe(styled, use_container_width=True, hide_index=True, height=500)


# ── Tab 4: PBS detail ──────────────────────────────────────
with tab_pbs:
    if df_pbs.empty:
        st.info("No vehicles currently in PBS stage.")
    else:
        f1, f2, f3 = st.columns(3)
        models_pbs   = ["All"] + sorted(df_pbs["MODEL_NAME"].dropna().unique().tolist())
        buckets_pbs  = ["All"] + [b for b in BUCKET_ORDER if b in df_pbs["Ageing"].values]
        shops_pbs    = ["All"] + sorted(df_pbs["SHOP"].dropna().unique().tolist())

        sel_model_pbs  = f1.selectbox("Model",  models_pbs,  key="pbs_model")
        sel_bucket_pbs = f2.selectbox("Ageing", buckets_pbs, key="pbs_bucket")
        sel_shop_pbs   = f3.selectbox("Shop",   shops_pbs,   key="pbs_shop")

        view = df_pbs.copy()
        if sel_model_pbs  != "All": view = view[view["MODEL_NAME"] == sel_model_pbs]
        if sel_bucket_pbs != "All": view = view[view["Ageing"]     == sel_bucket_pbs]
        if sel_shop_pbs   != "All": view = view[view["SHOP"]       == sel_shop_pbs]

        disp_cols = {
            "SR NO":            "Sr No",
            "VIN":              "VIN",
            "BIW NUMBER":       "BIW Number",
            "VEHICLE CODE":     "Vehicle Code",
            "MODEL_NAME":       "Product",
            "SALES DESCRIPTION":"Sales Description",
            "COLOUR":           "Colour",
            "SHOP":             "Shop",
            "PBS LIFT":         "PBS Lift",
            "HOLD BY":          "Hold By",
            "aging_days":       "Days",
            "Ageing":           "Ageing",
            "Reason_for_aging": "Reason for aging"
        }
        available = [c for c in disp_cols if c in view.columns]
        view_disp = view[available].rename(columns=disp_cols)

        st.caption(f"Showing {len(view_disp)} of {len(df_pbs)} records")

        styled = view_disp.style.map(
            _style_aging, subset=["Ageing"]
        )
        st.dataframe(styled, use_container_width=True, hide_index=True, height=500)


# ── Tab 5: Hold Cab Report ──────────────────────────────────
with tab_hold:
    if df_hold_cabs.empty:
        st.info("No cabs currently on hold between PTCED and PBS stages.")
    else:
        # Filters
        f1, f2 = st.columns(2)
        agencies_h  = ["All"] + sorted(df_hold_cabs["Agency"].dropna().unique().tolist())
        locations_h = ["All"] + sorted(df_hold_cabs["Location"].dropna().unique().tolist())

        sel_agency_h   = f1.selectbox("Agency",   agencies_h,   key="hold_agency")
        sel_location_h = f2.selectbox("Location", locations_h,  key="hold_location")

        view = df_hold_cabs.copy()
        if sel_agency_h   != "All": view = view[view["Agency"] == sel_agency_h]
        if sel_location_h != "All": view = view[view["Location"] == sel_location_h]

        disp_cols = {
            "SR NO":         "Sr No",
            "VIN":           "VIN",
            "BIW NUMBER":    "BIW No",
            "VEHICLE CODE":  "Vehicle Code",
            "PRODUCT":       "Product",
            "COLOUR":        "Colour",
            "PTCED":         "PTCED",
            "PBS LIFT":      "PBS Lift",
            "Days":          "Days",
            "HOLD BY":       "Hold By",
            "Reason":        "Reason",
            "Location":      "Location",
            "Agency":        "Agency",
        }
        available = [c for c in disp_cols if c in view.columns]
        view_disp = view[available].rename(columns=disp_cols)

        st.caption(f"Showing {len(view_disp)} of {len(df_hold_cabs)} records")
        st.dataframe(view_disp, use_container_width=True, hide_index=True, height=500)


# ── Footer ──────────────────────────────────────────────────
st.markdown(
    """
    <div style="text-align: center; color: #64748b; font-size: 0.85rem; margin-top: 4rem; padding-top: 1rem; border-top: 1px solid rgba(100, 180, 255, 0.1);">
        <p>© 2026 TML Paint Shop. All rights reserved.</p>
        <p>App designed & developed by <strong>Nikhil Waradkar</strong></p>
    </div>
    """,
    unsafe_allow_html=True,
)
