"""Did published tuition outrun inflation?  -  DATA602 Group 10 (Task F)
Run:  streamlit run app.py
"""
import altair as alt
import pandas as pd
import streamlit as st

import tuition_logic as tl

st.set_page_config(page_title="Did tuition outrun inflation?", layout="wide")


@st.cache_data
def get_data():
    return tl.load()


df = get_data()
cpi = tl.cpi_by_year(df)

st.title("Did published tuition outrun inflation?")
st.caption("10 US public universities, FY2017–FY2026 · published (list) prices from official schedules · "
           "inflation = BLS CPI-U averaged July–June · DATA602 Group 10")

# ---- Controls: each one changes which prices the answer is about -----------------------------------------
c1, c2, c3 = st.columns([1, 1, 2])
level = c1.radio("Student level", ["All", "Undergraduate", "Graduate"], horizontal=True)
residency = c2.radio("Residency", ["All", "In-State", "Out-of-State"], horizontal=True)
all_unis = sorted(df["university_name"].unique())
unis = c3.multiselect("Universities", all_unis, default=all_unis)

sel = tl.apply_filters(df, level, residency, unis)

if sel.empty:
    st.info("No prices match this selection. Pick at least one university, or widen level or residency.")
    st.stop()

idx = tl.chained_index(sel, cpi)
head = tl.headline(sel)

# ---- The message ------------------------------------------------------------------------------------------
if head is None or idx["tuition_index"].notna().sum() < 2:
    st.info("Too few years for a growth comparison in this selection (each price needs at least two years "
            "with complete inflation data).")
else:
    verdict = "slower than" if head["real"] < 0 else "faster than"
    st.subheader(f"Tuition grew {verdict} inflation: {head['tuition']:.2f}% a year vs {head['cpi']:.2f}% for CPI")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Tuition growth / year", f"{head['tuition']:.2f}%")
    m2.metric("Inflation (CPI) / year", f"{head['cpi']:.2f}%")
    m3.metric("Real growth / year", f"{head['real']:+.2f}%")
    m4.metric("Prices that lost ground to inflation", f"{head['share_below_cpi']:.0f}% of {head['series']}")

# ---- One chart: tuition index vs CPI ---------------------------------------------------------------------
long = idx.melt(id_vars=["fy", "series_used"], value_vars=["tuition_index", "cpi_index"],
                var_name="line", value_name="index").dropna(subset=["index"])
long["line"] = long["line"].map({"tuition_index": "Published tuition", "cpi_index": "Everyday prices (CPI)"})
chart = (alt.Chart(long)
         .mark_line(point=True, strokeWidth=3)
         .encode(x=alt.X("fy:O", title="Fiscal year (FY2025 = 2024–25 school year)", axis=alt.Axis(labelAngle=0)),
                 y=alt.Y("index:Q", title=f"Index ({int(idx['fy'].min())} = 100)", scale=alt.Scale(zero=False)),
                 color=alt.Color("line:N", title=None,
                                 scale=alt.Scale(domain=["Published tuition", "Everyday prices (CPI)"],
                                                 range=["#D98E04", "#C0392B"]),
                                 legend=alt.Legend(orient="top")),
                 strokeDash=alt.StrokeDash("line:N", legend=None,
                                           scale=alt.Scale(domain=["Published tuition", "Everyday prices (CPI)"],
                                                           range=[[1, 0], [6, 4]])),
                 tooltip=[alt.Tooltip("fy:O", title="Fiscal year"), alt.Tooltip("line:N", title=""),
                          alt.Tooltip("index:Q", title="Index", format=".1f"),
                          alt.Tooltip("series_used:Q", title="Price series compared")])
         .properties(height=420))
ref = alt.Chart(pd.DataFrame({"y": [100]})).mark_rule(color="#9AA5B5").encode(y="y:Q")
st.altair_chart(ref + chart, width="stretch")
if idx["tuition_index"].isna().any():
    st.caption("The tuition line stops where this selection has no prices in two consecutive years "
               "(for example Purdue FY2020–21), because growth across a gap would have to be guessed.")

st.caption("How to read it: 100 = the first year's price; 130 = 30% higher. The tuition line chains the average "
           "year-over-year change of prices present in both years, so a university entering or leaving the "
           "selection does not move the line. FY2026 has no CPI point: BLS never published October 2025 CPI. "
           "List prices only — grants and discounts are not included.")

# ---- Search the underlying prices --------------------------------------------------------------------------
with st.expander("Search the prices behind this answer"):
    q = st.text_input("Program contains", placeholder="e.g. Nursing, MBA, General")
    g = tl.series_growth(sel)
    meta = (sel.sort_values("fy").groupby("series_id")
               [["university_name", "student_level", "residency_status", "program_label", "rate_type"]].first())
    table = meta.join(g[["first_fy", "last_fy", "tuition_cagr", "cpi_cagr", "real_cagr"]], how="inner")
    if q:
        table = table[table["program_label"].str.contains(q, case=False, na=False)]
    if table.empty:
        st.write("No price series match.")
    else:
        st.dataframe(table.sort_values("real_cagr").rename(columns={
            "university_name": "University", "student_level": "Level", "residency_status": "Residency",
            "program_label": "Program", "rate_type": "Rate type", "first_fy": "From FY", "last_fy": "To FY",
            "tuition_cagr": "Tuition %/yr", "cpi_cagr": "CPI %/yr", "real_cagr": "Real %/yr"}).round(2),
            width="stretch", hide_index=True)
