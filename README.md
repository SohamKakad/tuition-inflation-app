# Did published tuition outrun inflation? — interactive app (DATA602 Group 10, Task F)

One question, one chart, three controls. The app compares published tuition at 10 US public universities
(FY2017–FY2026) with everyday prices (BLS CPI-U), and lets you narrow the comparison by **student level**,
**residency** and **university**. A search box under the chart lists the price series behind the answer.

**Live app:** [TO ADD: https://<your-app>.streamlit.app]

## What it shows

- **Headline:** average yearly growth of tuition vs CPI over the same years, per price series (each price
  counts once), plus the share of prices that lost ground to inflation. Same method as the final report.
- **Chart:** tuition index vs CPI index (first year = 100). The tuition line chains the average year-over-year
  change of prices present in both years, so universities entering or leaving the selection don't move it.
- FY2026 has no CPI point (BLS never published October 2025 CPI). These are list prices; aid is not included.

## Run locally

```bash
git clone <this repo>
cd <this repo>
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py                                    # opens http://localhost:8501
```

## Data

`data/tuition_clean.csv` is the curated dataset produced by the project notebook (1,958 records, 48 fields).
It contains only published institutional prices and CPI values: no personal data, no credentials.
`data/tuition_dataset.csv` (raw scrape, before cleaning) is needed only for `verify.py`.

## Verify

```bash
python verify.py      # recomputes three numbers from the raw data, runs edge cases, writes verification_log.md
```

## Files

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit interface |
| `tuition_logic.py` | Filtering, index and growth calculations (no UI), used by the app and by `verify.py` |
| `verify.py` | Verification checks and log |
| `requirements.txt` | Dependencies |
| `data/` | `tuition_clean.csv` (app), `tuition_dataset.csv` (verification only) |

AI disclosure: the app code was drafted with Claude (Anthropic) and reviewed, run and verified by the team
(see `verification_log.md`).
