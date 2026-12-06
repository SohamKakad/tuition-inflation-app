"""Calculations behind the app, kept apart from the UI so they can be checked in verify.py."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA_FILE = Path(__file__).parent / "data" / "tuition_clean.csv"

COLUMNS = ["series_id", "university_name", "fy", "student_level", "residency_status", "enrollment_status",
           "program_label", "rate_type", "tuition_or_program_rate_usd", "pct_change_yoy", "cpi_index_value",
           "cpi_fiscal_complete", "qa_flag_conflicting_price", "qa_flag_source_break"]


def load(path=DATA_FILE) -> pd.DataFrame:
    df = pd.read_csv(path, usecols=COLUMNS)
    for col in ["cpi_fiscal_complete", "qa_flag_conflicting_price", "qa_flag_source_break"]:
        df[col] = df[col].astype(str).str.lower().eq("true")
    return df


def apply_filters(df, level="All", residency="All", universities=None):
    out = df
    if level != "All":
        out = out[out["student_level"] == level]
    if residency != "All":
        out = out[out["residency_status"] == residency]
    if universities is not None:
        out = out[out["university_name"].isin(universities)]
    return out


def cpi_by_year(df) -> pd.Series:
    """CPI-U fiscal-year average; incomplete years (FY2026: 11 months) are left out."""
    cpi = df[df["cpi_fiscal_complete"]].groupby("fy")["cpi_index_value"].first()
    return cpi.sort_index()


def chained_index(sel, cpi: pd.Series) -> pd.DataFrame:
    """Tuition index (first year = 100) chained from the average year-over-year change of the
    price series present in BOTH years. Chaining keeps the line from jumping when a university
    enters or leaves the selection (e.g. Purdue has no FY2026 document). CPI uses the same base year."""
    years = sorted(sel["fy"].unique())
    if len(years) < 2:
        return pd.DataFrame(columns=["fy", "tuition_index", "cpi_index", "series_used"])
    yoy = (sel.dropna(subset=["pct_change_yoy"])            # blank at series starts, gaps, breaks, conflicts
              .groupby("fy")["pct_change_yoy"].agg(["mean", "size"]))
    rows, level = [], 100.0
    base = years[0]
    for fy in years:
        used = 0
        if fy != base:
            if fy not in yoy.index:
                level = np.nan                                 # no comparable change: the line stops
            else:
                level = level * (1 + yoy.loc[fy, "mean"] / 100)
                used = int(yoy.loc[fy, "size"])
        cpi_val = cpi.get(fy, np.nan) / cpi.get(base, np.nan) * 100 if base in cpi.index else np.nan
        rows.append({"fy": fy, "tuition_index": level, "cpi_index": cpi_val, "series_used": used})
    return pd.DataFrame(rows)


def series_growth(sel) -> pd.DataFrame:
    """Per price series: yearly growth of tuition and of CPI over the SAME years (those with complete CPI),
    stopping before a known source break and ignoring conflicting-price rows."""
    s = sel[~sel["qa_flag_conflicting_price"] & sel["cpi_fiscal_complete"]].sort_values(["series_id", "fy"])
    brk = sel[sel["qa_flag_source_break"]].groupby("series_id")["fy"].min()
    s = s[s["fy"] < s["series_id"].map(brk).fillna(np.inf)]
    g = s.groupby("series_id").agg(first_fy=("fy", "first"), last_fy=("fy", "last"),
                                   p0=("tuition_or_program_rate_usd", "first"),
                                   p1=("tuition_or_program_rate_usd", "last"),
                                   c0=("cpi_index_value", "first"), c1=("cpi_index_value", "last"))
    g = g[g["last_fy"] > g["first_fy"]]
    span = g["last_fy"] - g["first_fy"]
    g["tuition_cagr"] = ((g["p1"] / g["p0"]) ** (1 / span) - 1) * 100
    g["cpi_cagr"] = ((g["c1"] / g["c0"]) ** (1 / span) - 1) * 100
    g["real_cagr"] = (((1 + g["tuition_cagr"] / 100) / (1 + g["cpi_cagr"] / 100)) - 1) * 100
    return g


def headline(sel):
    """Average yearly growth across series (each price counts once), as in the report."""
    g = series_growth(sel)
    if g.empty:
        return None
    return {"series": len(g), "tuition": g["tuition_cagr"].mean(), "cpi": g["cpi_cagr"].mean(),
            "real": g["real_cagr"].mean(), "share_below_cpi": (g["real_cagr"] < 0).mean() * 100}
