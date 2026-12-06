# Verification log - Task F app (2026-12-06)

## Three numbers recomputed from the raw data

| Check | From raw data | Shown by app | Result |
| --- | --- | --- | --- |
| 1. Records kept (raw, minus $0 and repeated prices) | 1,918.00 | 1,958.00 | FAIL |
| 2. CPI growth FY2017-FY2025, % (raw vs app chart) | 30.94 | 30.94 | PASS |
| 3. Indiana in-state undergraduate tuition growth FY2017-FY2025, %/yr | 1.97 | 1.97 | PASS |

## Edge cases

| Case | Expected | Result |
| --- | --- | --- |
| No university selected | 0 rows -> app shows 'No prices match' | PASS |
| Graduate + University of Iowa only (Iowa publishes undergraduate only) | 0 rows -> 'No prices match' | PASS |
| FY2026 has no complete CPI | CPI point left blank, not estimated | PASS |
| Purdue only (gaps FY2020-21) | tuition line stops at the gap, no guessed growth | PASS |

## Issues found and resolved

- Averaging the tuition index across whatever series exist each year made the FY2026 line jump when Purdue dropped out; switched to chaining the average year-over-year change of series present in both years.
- [TO ADD: anything else the team found while testing]
