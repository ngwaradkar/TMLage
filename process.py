"""
process.py - Core processing logic for TML Paint Aging Report
Reads PPC Float Report (XLSB/XLSX) and generates Paint & WBS Ageing Analysis Excel.
"""

import os
import tempfile
import datetime
from io import BytesIO
from typing import List, Set

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ─────────────────────────────────────────────
#  Product code → display name mapping
#  TAYRONA (Safari EV) excluded – single car,
#  project under development
# ─────────────────────────────────────────────
PRODUCT_MAP = {
    "HORNBILL": "Punch",
    "NOVA":     "Nova",
    "ETURNA":   "eTurna",
    "Q5":       "Harrier",
    "GRAVITAS": "Safari",
    # TAYRONA → excluded
}

MODEL_ORDER = ["Punch", "Nova", "Harrier", "Safari", "eTurna"]

BUCKET_ORDER = [
    "More than 15 days",
    "11 to 15 Days",
    "8 to 10 Days",
    "4 To 7 Days",
    "2 to 3 Days",
    "1 Day",
]

# Excel colour codes for aging buckets (green → red gradient)
BUCKET_FILLS = {
    "1 Day":              "E2EFDA",
    "2 to 3 Days":        "FFF2CC",
    "4 To 7 Days":        "FCE4D6",
    "8 to 10 Days":       "F4CCCC",
    "11 to 15 Days":      "EA9999",
    "More than 15 days":  "C00000",
}

BUCKET_FONT_WHITE = {"More than 15 days", "11 to 15 Days"}


# ─────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────

def _parse_dt(val) -> datetime.datetime | None:
    """Parse a datetime from string or existing datetime object."""
    if val is None:
        return None
    s = str(val).strip()
    if s in ("None", "", "nan", "NaN", "NaT"):
        return None
    for fmt in ("%d/%m/%Y %I:%M:%S %p", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def _aging_days(
    event_dt: datetime.datetime | None,
    analysis_date: datetime.date,
    holiday_dates: Set[datetime.date],
) -> int:
    """
    Calendar days from event_dt date to analysis_date,
    minus any holidays that fall strictly between the two dates.
    Returns 0 if same day or event is in the future.
    """
    if event_dt is None:
        return 0
    event_d = event_dt.date()
    if event_d >= analysis_date:
        return 0                        # same day or future → exclude
    total = (analysis_date - event_d).days
    holidays_between = sum(1 for h in holiday_dates if event_d < h < analysis_date)
    return max(0, total - holidays_between)


def _bucket_label(days: int) -> str | None:
    if days <= 0:
        return None
    if days == 1:
        return "1 Day"
    if days <= 3:
        return "2 to 3 Days"
    if days <= 7:
        return "4 To 7 Days"
    if days <= 10:
        return "8 to 10 Days"
    if days <= 15:
        return "11 to 15 Days"
    return "More than 15 days"


# ─────────────────────────────────────────────
#  File reading
# ─────────────────────────────────────────────

def _read_xlsb(file_bytes: bytes) -> pd.DataFrame:
    from pyxlsb import open_workbook
    with tempfile.NamedTemporaryFile(suffix=".xlsb", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    try:
        with open_workbook(tmp_path) as wb:
            sname = wb.sheets[0]
            with wb.get_sheet(sname) as sheet:
                rows = [[cell.v for cell in row] for row in sheet.rows()]
    finally:
        os.unlink(tmp_path)

    df = pd.DataFrame(rows)
    if df.empty:
        raise ValueError("Uploaded XLSB file appears to be empty.")
    # Strip whitespace from column names (pyxlsb can return trailing spaces)
    df.columns = [str(c).strip() if c is not None else "" for c in df.iloc[0]]
    df = df.iloc[1:].reset_index(drop=True)
    return df


def _read_xlsx(file_bytes: bytes) -> pd.DataFrame:
    df = pd.read_excel(BytesIO(file_bytes), header=0)
    # Strip whitespace from column names for consistency
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _read_csv(file_bytes: bytes) -> pd.DataFrame:
    try:
        df = pd.read_csv(BytesIO(file_bytes), header=0, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(BytesIO(file_bytes), header=0, encoding="cp1252")
    # Strip whitespace from column names for consistency
    df.columns = [str(c).strip() for c in df.columns]
    return df


def read_float_report(file_bytes: bytes, filename: str) -> pd.DataFrame:
    fn_lower = filename.lower()
    if fn_lower.endswith(".xlsb"):
        return _read_xlsb(file_bytes)
    elif fn_lower.endswith(".csv"):
        return _read_csv(file_bytes)
    return _read_xlsx(file_bytes)


# ─────────────────────────────────────────────
#  Main processing entry point
# ─────────────────────────────────────────────

def process_aging(
    file_bytes: bytes,
    filename: str,
    analysis_date: datetime.date,
    holidays: List[datetime.date],
) -> tuple:
    """
    Generate aging report from PPC Float Report.

    Returns
    -------
    excel_bytes : bytes
        The generated Excel workbook as bytes.
    df_biw : pd.DataFrame
        Detail records for BIW to PT analysis.
    df_pt : pd.DataFrame
        Detail records for PT to PBS analysis.
    summary_biw : dict
        Pivot counts for BIW to PT summary.
    summary_pt : dict
        Pivot counts for PT to PBS summary.
    """
    holiday_dates: Set[datetime.date] = set()
    for h in holidays:
        if isinstance(h, datetime.datetime):
            holiday_dates.add(h.date())
        elif isinstance(h, datetime.date):
            holiday_dates.add(h)

    df = read_float_report(file_bytes, filename)

    # ── Normalise column names: strip all whitespace ──
    df.columns = [str(c).strip() for c in df.columns]

    # Build uppercase lookup to find columns case/space-insensitively
    col_upper = {str(c).upper(): str(c) for c in df.columns}

    def _col(name: str) -> str:
        """Find the actual column name regardless of whitespace/case."""
        if name in df.columns:
            return name
        key = name.strip().upper()
        if key in col_upper:
            return col_upper[key]
        
        # Check if they uploaded an output/summary template file
        cols_str = str(list(df.columns))
        if "Unnamed: 0" in cols_str or "SR NO" in cols_str and "Ageing" in cols_str:
            raise ValueError(
                f"Required column '{name}' is missing. It looks like you uploaded the "
                f"**Paint and WBS Ageing analysis** output report/template by mistake instead of the "
                f"raw **PPC Float Report**! Please upload the raw Float Report (containing columns "
                f"like BIW LIFTING, PTCED, PBS LIFT, PRODUCT, etc.)."
            )
        else:
            raise ValueError(
                f"Required column '{name}' was not found in the uploaded file. "
                f"Available columns: {list(df.columns)}. "
                f"Please ensure you are uploading the correct PPC Float Report."
            )

    biw_col   = _col("BIW LIFTING")
    ptced_col = _col("PTCED")
    pbs_col   = _col("PBS LIFT")
    prod_col  = _col("PRODUCT")

    # Parse timestamp columns
    df["BIW_DT"]  = df[biw_col].apply(_parse_dt)
    df["PTCED_DT"] = df[ptced_col].apply(_parse_dt)
    df["PBS_DT"]   = df[pbs_col].apply(_parse_dt)

    # Apply product mapping; TAYRONA rows drop out (map returns NaN)
    df["MODEL_NAME"] = df[prod_col].map(PRODUCT_MAP)
    df_valid = df[df["MODEL_NAME"].notna()].copy()

    # ── BIW to PT: BIW LIFTING filled, PTCED empty ──
    df_biw = df_valid[
        df_valid["BIW_DT"].notna() & df_valid["PTCED_DT"].isna()
    ].copy()
    df_biw["aging_days"] = df_biw["BIW_DT"].apply(
        lambda x: _aging_days(x, analysis_date, holiday_dates)
    )
    df_biw = df_biw[df_biw["aging_days"] > 0].copy()   # exclude same-day
    df_biw["Ageing"] = df_biw["aging_days"].apply(_bucket_label)
    df_biw = df_biw.sort_values("BIW_DT").reset_index(drop=True)
    df_biw["SR NO"] = range(1, len(df_biw) + 1)

    # ── PT to PBS: PTCED filled, PBS LIFT empty ──
    df_pt = df_valid[
        df_valid["PTCED_DT"].notna() & df_valid["PBS_DT"].isna()
    ].copy()
    df_pt["aging_days"] = df_pt["PTCED_DT"].apply(
        lambda x: _aging_days(x, analysis_date, holiday_dates)
    )
    df_pt = df_pt[df_pt["aging_days"] > 0].copy()      # exclude same-day
    df_pt["Ageing"] = df_pt["aging_days"].apply(_bucket_label)
    df_pt = df_pt.sort_values("PTCED_DT").reset_index(drop=True)
    df_pt["SR NO"] = range(1, len(df_pt) + 1)

    summary_biw = _pivot(df_biw)
    summary_pt  = _pivot(df_pt)

    excel_bytes = _build_excel(df_biw, df_pt, analysis_date)

    return excel_bytes, df_biw, df_pt, summary_biw, summary_pt


# ─────────────────────────────────────────────
#  Summary pivot helper
# ─────────────────────────────────────────────

def _pivot(df: pd.DataFrame) -> dict:
    """Returns {model: {bucket: count, 'Total': count}} for all models."""
    result = {}
    for model in MODEL_ORDER:
        sub = df[df["MODEL_NAME"] == model]
        row = {b: int((sub["Ageing"] == b).sum()) for b in BUCKET_ORDER}
        row["Total"] = len(sub)
        result[model] = row
    return result


# ─────────────────────────────────────────────
#  Excel building
# ─────────────────────────────────────────────

def _build_excel(
    df_biw: pd.DataFrame,
    df_pt:  pd.DataFrame,
    analysis_date: datetime.date,
) -> bytes:
    wb = Workbook()

    _fill_summary(wb.active, df_biw, df_pt)
    wb.active.title = "Summary"

    ws_biw = wb.create_sheet("BIW to PT")
    _fill_detail(ws_biw, df_biw, "BIW LIFTING")

    ws_pt = wb.create_sheet("PT to PBS")
    _fill_detail(ws_pt, df_pt, "PTCED")

    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def _styles() -> dict:
    """Return a shared dict of openpyxl style objects."""
    def fill(hex_color):
        return PatternFill("solid", fgColor=hex_color)

    def border():
        thin = Side(style="thin", color="B8CCE4")
        return Border(left=thin, right=thin, top=thin, bottom=thin)

    return dict(
        # fills
        f_header=fill("1F4E79"),
        f_model0=fill("DEEAF1"),
        f_model1=fill("EBF3FB"),
        f_total =fill("BDD7EE"),
        f_white =fill("FFFFFF"),
        f_jblock=fill("F2F8FC"),
        # bucket fills built lazily
        f_bucket={k: fill(v) for k, v in BUCKET_FILLS.items()},
        # fonts
        fnt_hdr  =Font(name="Calibri", bold=True, color="FFFFFF",  size=11),
        fnt_title=Font(name="Calibri", bold=True, color="1F4E79",  size=12),
        fnt_total=Font(name="Calibri", bold=True,                   size=10),
        fnt_body =Font(name="Calibri",                              size=10),
        fnt_white=Font(name="Calibri", bold=True, color="FFFFFF",  size=10),
        # alignment
        center=Alignment(horizontal="center", vertical="center"),
        left  =Alignment(horizontal="left",   vertical="center"),
        # border
        bdr=border(),
    )


def _fill_summary(ws, df_biw, df_pt):
    s = _styles()

    for i, w in enumerate([5, 26, 20, 15, 15, 13, 13, 10, 10], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    def write_section(df, start_row, section_title, lift_label):
        r = start_row
        ws.row_dimensions[r].height = 18

        # Section title
        ws.merge_cells(f"B{r}:I{r}")
        c = ws.cell(r, 2, section_title)
        c.font = s["fnt_title"]
        c.alignment = s["left"]
        r += 2

        # Column headers
        ws.row_dimensions[r].height = 22
        headers = ["Model"] + BUCKET_ORDER + ["Total"]
        for ci, h in enumerate(headers, 2):
            c = ws.cell(r, ci, h)
            c.fill = s["f_header"]
            c.font = s["fnt_hdr"]
            c.alignment = s["center"]
            c.border = s["bdr"]
        r += 1

        # Model rows
        pivot = _pivot(df)
        for mi, model in enumerate(MODEL_ORDER):
            ws.row_dimensions[r].height = 18
            row_data = pivot[model]
            fill = s["f_model0"] if mi % 2 == 0 else s["f_model1"]

            c = ws.cell(r, 2, model)
            c.fill = fill; c.font = s["fnt_body"]; c.alignment = s["left"]; c.border = s["bdr"]

            for ci, bucket in enumerate(BUCKET_ORDER, 3):
                val = row_data[bucket]
                c = ws.cell(r, ci, val if val else None)
                c.fill = fill; c.font = s["fnt_body"]; c.alignment = s["center"]; c.border = s["bdr"]

            total = row_data["Total"]
            c = ws.cell(r, 9, total if total else None)
            c.fill = fill; c.font = s["fnt_total"]; c.alignment = s["center"]; c.border = s["bdr"]
            r += 1

        # Total lift row
        ws.row_dimensions[r].height = 20
        c = ws.cell(r, 2, lift_label)
        c.fill = s["f_total"]; c.font = s["fnt_total"]; c.alignment = s["left"]; c.border = s["bdr"]

        for ci, bucket in enumerate(BUCKET_ORDER, 3):
            val = sum(pivot[m][bucket] for m in MODEL_ORDER)
            c = ws.cell(r, ci, val)
            c.fill = s["f_total"]; c.font = s["fnt_total"]; c.alignment = s["center"]; c.border = s["bdr"]

        c = ws.cell(r, 9, len(df))
        c.fill = s["f_total"]; c.font = s["fnt_total"]; c.alignment = s["center"]; c.border = s["bdr"]
        r += 1

        # J Block row  (tracked separately – zero unless J-Block shop data present)
        ws.row_dimensions[r].height = 18
        j_fill = s["f_jblock"]
        c = ws.cell(r, 2, "J Block")
        c.fill = j_fill; c.font = s["fnt_body"]; c.alignment = s["left"]; c.border = s["bdr"]
        for ci in range(3, 9):
            c = ws.cell(r, ci, None)
            c.fill = j_fill; c.border = s["bdr"]; c.font = s["fnt_body"]; c.alignment = s["center"]
        c = ws.cell(r, 9, 0)
        c.fill = j_fill; c.font = s["fnt_body"]; c.alignment = s["center"]; c.border = s["bdr"]
        r += 1
        return r

    row = 2
    row = write_section(df_biw, row, "BIW to PT- Age Analysis",  "BIW to PT Lift")
    row += 1    # blank
    write_section(df_pt, row, "PT to PBS- Age Analysis", "PT to PBS Lift")


def _fill_detail(ws, df: pd.DataFrame, date_col: str):
    s = _styles()

    col_widths = [8, 15, 16, 14, 8, 26, 18]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Header row
    ws.row_dimensions[1].height = 22
    headers = ["SR NO", "BIW NUMBER", "PRODUCT", "COLOUR", "SHOP", date_col, "Ageing"]
    for ci, h in enumerate(headers, 1):
        c = ws.cell(1, ci, h)
        c.fill = s["f_header"]
        c.font = s["fnt_hdr"]
        c.alignment = s["center"]
        c.border = s["bdr"]

    # Data rows
    for ri, (_, row) in enumerate(df.iterrows(), 2):
        ws.row_dimensions[ri].height = 16
        is_alt = (ri % 2 == 0)
        row_fill = s["f_model1"] if is_alt else s["f_white"]

        ageing = row.get("Ageing", "")
        bucket_fill = s["f_bucket"].get(ageing, s["f_white"])
        bucket_font = s["fnt_white"] if ageing in BUCKET_FONT_WHITE else s["fnt_body"]

        vals = [
            int(row.get("SR NO", ri - 1)),
            row.get("BIW NUMBER", ""),
            row.get("MODEL_NAME", ""),
            row.get("COLOUR", ""),
            row.get("SHOP", ""),
            row.get(date_col, row.get(date_col.strip(), "")),
            ageing,
        ]

        for ci, val in enumerate(vals, 1):
            c = ws.cell(ri, ci)
            c.value = val if val is not None else ""
            if ci == 7:          # Ageing column – colour coded
                c.fill = bucket_fill
                c.font = bucket_font
            else:
                c.fill = row_fill
                c.font = s["fnt_body"]
            c.alignment = s["left"] if ci == 2 else s["center"]
            c.border = s["bdr"]
