# Campus Food Services Survey – Student Satisfaction Insights

End-to-end survey analysis of campus mess and café services: questionnaire design → data cleaning and coding → cross-tabs and significance tests → charts, an Excel workbook and a Power BI dashboard → recommendations.

> **About the data in this repo:** `data/raw/sample_responses.csv` is a **synthetic sample** produced by [`sample_data.py`](src/survey/sample_data.py). It has the same format as the Google Forms export, including the usual mess (inconsistent hostel names, blanks, duplicates), so the pipeline can be run and tested by anyone. The real student responses are not published. To analyse a real export, run `python -m survey.run --input data/raw/responses.csv`.

**Tools:** Google Forms · Python (pandas, SciPy) · Excel · Power BI

## Pipeline

```
Google Forms export (CSV)
   │
   ▼  clean.py
Standardise hostel/year · remove duplicates · drop straight-liners · fill skipped ratings
code open-ended answers into themes · derive mess_index and satisfied flag
   │
   ▼  analysis.py
Likert distributions · cross-tabs (hostel × satisfied, year × satisfied)
Chi-square · Welch t-tests · one-way ANOVA · key-driver correlations · ranked-issue scores
   │
   ▼  run.py
reports/survey_analysis.xlsx · reports/figures/*.png · reports/findings.md
data/processed/clean_responses.csv → Power BI
```

## Questionnaire

16 questions: profile (hostel, year, plan, meals), 8 Likert ratings (taste, variety, hygiene, portion, timings, staff, value, overall), café usage and value, a top-3 ranking of what to improve, and one open-ended suggestion. Full text and coding scheme: [`survey/questionnaire.md`](survey/questionnaire.md).

## Results on the sample data

![Ratings](reports/figures/likert_ratings.png)

| | |
|---|---|
| Responses after cleaning | 210 of 218 (4 duplicates, 4 straight-liners removed) |
| Overall satisfaction | 2.99 / 5 (22% satisfied, 25% dissatisfied) |
| Weakest area | Variety (2.35, 56% dissatisfied) |
| Top-ranked issue | Variety, then hygiene and taste |

**Significance tests (α = 0.05)**

| Question | Test | p | Result |
|---|---|---|---|
| Hygiene lower in Block C? | Welch t-test | < 0.001 | Yes: 1.85 vs 2.87 (d = 1.08) |
| Hygiene differs across blocks? | ANOVA | < 0.001 | Yes (η² = 0.20) |
| Juniors vs seniors on overall rating | Welch t-test | 0.005 | Seniors less satisfied (3.09 vs 2.78) |
| Special plan tastes better than Veg? | Welch t-test | 0.009 | Yes (3.50 vs 3.01) |
| Satisfied share by hostel / year / plan | Chi-square | > 0.2 | No significant difference |

A useful lesson from the tests: the **chi-square on the satisfied/not-satisfied split** found no difference by year, but the **t-test on the full 1–5 score** did. Turning a 5-point scale into yes/no throws away information.

![Priority matrix](reports/figures/priority_matrix.png)

The priority matrix plots each attribute's current score against how strongly it moves overall satisfaction. **Value for money, hygiene and variety** sit in the "low score, high impact" corner, so they're the ones to fix first.

Full write-up: [`reports/findings.md`](reports/findings.md) · Workbook: [`reports/survey_analysis.xlsx`](reports/survey_analysis.xlsx)

### Recommendations
1. **Rotate the menu** on a 4-week cycle, with students voting on one dish each week.
2. **Hygiene audit in Block C**, starting with plate washing and table cleaning between rushes.
3. **Follow up with seniors** to find out what has changed for them (usually menu fatigue).

## Excel workbook

`reports/survey_analysis.xlsx` has one sheet per analysis: attribute scores, Likert distribution, hostel × satisfied and year × satisfied cross-tabs, means by hostel and year, top issues, key drivers, significance tests, suggestion themes and the full clean data (ready for pivot tables).

## Power BI

`data/processed/clean_responses.csv` is the dashboard source. Build steps, page layout and DAX measures (`% Satisfied`, `Net Satisfaction`, `Hygiene Gap vs Campus`, …) are in [`powerbi/`](powerbi/).

## Run it

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m survey.sample_data    # regenerate the sample (optional)
PYTHONPATH=src python -m survey.run            # analyse it
pytest -q
```

## Project structure

```
survey/questionnaire.md    questions and coding scheme
src/survey/
  sample_data.py           synthetic sample in Google Forms format
  clean.py                 cleaning and coding
  analysis.py              stats, cross-tabs, tests
  run.py                   charts, Excel, findings
powerbi/                   dashboard guide and DAX measures
reports/                   generated outputs
tests/                     unit tests
```
