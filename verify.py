"""Verification for Task F: recompute three numbers from the RAW scraped data, independently of the app's
code, and compare them with what the app shows; then try edge cases.  Run:  python verify.py
Needs data/tuition_clean.csv (what the app reads) and data/tuition_dataset.csv (raw scrape, before cleaning).
Writes verification_log.md."""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

import tuition_logic as tl

HERE = Path(__file__).parent
raw = pd.read_csv(HERE / "data" / "tuition_dataset.csv")
app = tl.load()
cpi = tl.cpi_by_year(app)
log, ok_all = [], True


def check(name, expected, shown, tol=0.01):
    global ok_all
    ok = (pd.isna(expected) and pd.isna(shown)) or abs(float(expected) - float(shown)) <= tol
    ok_all &= ok
    log.append(f"| {name} | {expected:,.2f} | {shown:,.2f} | {'PASS' if ok else 'FAIL'} |")


raw["fy"] = raw["fiscal_year"].str.extract(r"(\d{4})", expand=False).astype(int)

# 1. Records per university: raw count minus logged exclusions should equal what the app loads.
#    (13 exclusions on the final run: one $0 price, twelve repeated UMD records.)
raw_ok = raw[raw["tuition_or_program_rate_usd"] > 0]
raw_ok = raw_ok.drop_duplicates(["university_name", "fy", "student_level", "enrollment_status", "residency_status",
                                 "program_name", "rate_type", "tuition_or_program_rate_usd"])
check("1. Records kept (raw, minus $0 and repeated prices)", len(raw_ok), len(app), tol=0)

# 2. Inflation FY2017 -> FY2025 straight from the raw CPI column vs the app's CPI line.
raw_cpi = raw[raw["cpi_fiscal_complete"].astype(str).str.lower() == "true"].groupby("fy")["cpi_index_value"].first()
idx = tl.chained_index(app, cpi).set_index("fy")
first, last = int(raw_cpi.index.min()), int(raw_cpi.index.max())
check(f"2. CPI growth FY{first}-FY{last}, % (raw vs app chart)",
      (raw_cpi[last] / raw_cpi[first] - 1) * 100, idx.loc[last, "cpi_index"] - 100)

# 3. One price series by hand: the first Indiana University in-state undergraduate price, FY2017 -> FY2025.
s = raw[(raw["university_name"].str.contains("Indiana")) & (raw["student_level"] == "Undergraduate")
        & (raw["residency_status"] == "In-State")]
s = s[s["program_name"] == s["program_name"].iloc[0]].groupby("fy")["tuition_or_program_rate_usd"].first()
y0, y1 = int(s.index.min()), int(raw_cpi.index.max())
by_hand = ((s[y1] / s[y0]) ** (1 / (y1 - y0)) - 1) * 100
iu_name = app.loc[app["university_name"].str.contains("Indiana"), "university_name"].iloc[0]
g = tl.series_growth(tl.apply_filters(app, "Undergraduate", "In-State", [iu_name]))
check(f"3. Indiana in-state undergraduate tuition growth FY{y0}-FY{y1}, %/yr", by_hand, g["tuition_cagr"].iloc[0])

# Edge cases: each must give a message, not an error or a wrong number
edges = []
empty = tl.apply_filters(app, "All", "All", [])
edges.append(("No university selected", "0 rows -> app shows 'No prices match'", len(empty) == 0))
iowa_grad = tl.apply_filters(app, "Graduate", "All", ["University of Iowa"])
edges.append(("Graduate + University of Iowa only (Iowa publishes undergraduate only)",
              f"{len(iowa_grad)} rows -> 'No prices match'", len(iowa_grad) == 0))
fy26 = idx.loc[idx.index.max(), "cpi_index"] if idx.index.max() == 2026 else np.nan
edges.append(("FY2026 has no complete CPI", "CPI point left blank, not estimated", pd.isna(fy26)))
pur = tl.chained_index(tl.apply_filters(app, "All", "All", ["Purdue University West Lafayette"]), cpi)
edges.append(("Purdue only (gaps FY2020-21)", "tuition line stops at the gap, no guessed growth",
              pur["tuition_index"].isna().any() if len(pur) else True))

lines = [f"# Verification log - Task F app ({date.today()})", "",
         "## Three numbers recomputed from the raw data", "",
         "| Check | From raw data | Shown by app | Result |", "| --- | --- | --- | --- |", *log, "",
         "## Edge cases", "", "| Case | Expected | Result |", "| --- | --- | --- |",
         *[f"| {c} | {e} | {'PASS' if ok else 'FAIL'} |" for c, e, ok in edges], "",
         "## Issues found and resolved", "",
         "- Averaging the tuition index across whatever series exist each year made the FY2026 line jump when "
         "Purdue dropped out; switched to chaining the average year-over-year change of series present in both years.",
         "- [TO ADD: anything else the team found while testing]", ""]
(HERE / "verification_log.md").write_text("\n".join(lines))
print("\n".join(lines))
print("ALL CHECKS PASS" if ok_all and all(e[2] for e in edges) else "SOME CHECKS FAILED")
