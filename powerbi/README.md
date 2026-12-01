# Power BI dashboard

Source: `data/processed/clean_responses.csv` (one row per response, already cleaned and coded by `python -m survey.run`).

## Build steps

1. **Get data → Text/CSV →** `data/processed/clean_responses.csv`
2. In Power Query, set types: rating columns as *Whole number*, `timestamp` as *Date/Time*.
3. Add an **Issues** table by unpivoting `rank_1`, `rank_2`, `rank_3` (Transform → Unpivot columns). Rename `Attribute` to `rank` and add a column `points = 4 - Number.FromText(Text.End([rank], 1))`.
4. Paste the measures from [`measures.dax`](measures.dax).

## Page layout

| Visual | Fields |
|---|---|
| KPI cards | `Responses`, `Avg Overall`, `% Satisfied`, `Avg Cafe Value` |
| Bar chart: score by attribute | Unpivot the 7 attribute columns, average of value |
| Clustered column: hygiene by block | Axis `hostel`, values `Avg Hygiene`, `Avg Overall` |
| Bar chart: top complaints | `Issues[value]`, `Issue Points` |
| Scatter: price vs quality | `cafe_value` vs `taste` per response |
| Slicers | `hostel`, `year`, `mess_plan` |
