> **Note:** these findings come from the synthetic SAMPLE dataset in `data/raw/`, not real survey responses. Run the pipeline on the real export to regenerate them.

# Campus Food Services Survey – Findings

## Data

- Raw responses: 218
- Duplicate submissions removed: 4
- Straight-line responses removed: 4
- Ratings outside the 1-5 scale treated as skipped: 0
- Skipped rating answers filled with the respondent's own mean: 9
- **Responses analysed: 210**

## Headline numbers

- Overall mess satisfaction: **2.99 / 5**, 22% satisfied, 25% dissatisfied
- Weakest area: **Variety** (mean 2.35, 56.2% dissatisfied)
- Strongest area: **Staff behaviour** (mean 3.58)
- Most-ranked issue to fix: **Variety**, followed by Hygiene and Taste
- Café value for money: 2.31 / 5
- Strongest driver of overall satisfaction: **Value for money** (ρ = 0.47)

## Statistical tests (α = 0.05)

| Question | Test | p-value | Effect size | Result |
|---|---|---|---|---|
| Is satisfaction linked to hostel block? | Chi-square (dof=3) | 0.241 | Cramér's V = 0.15 | No significant difference by hostel |
| Is satisfaction linked to year of study? | Chi-square (dof=1) | 0.207 | Cramér's V = 0.09 | No significant difference by year group |
| Is satisfaction linked to mess plan? | Chi-square (dof=2) | 0.829 | Cramér's V = 0.04 | No significant difference by mess plan |
| Do juniors and seniors rate the mess differently? | Welch t-test | 0.005 | Cohen's d = 0.40 | Junior (1st-2nd) mean 3.09 vs Senior (3rd-4th) 2.78: significant difference |
| Is hygiene rated lower in Block C? | Welch t-test | < 0.001 | Cohen's d = -1.08 | Block C mean 1.85 vs Other blocks 2.87: significant difference |
| Does the Special plan taste better than Veg? | Welch t-test | 0.009 | Cohen's d = 0.51 | Special mean 3.50 vs Veg 3.01: significant difference |
| Does hygiene rating differ across blocks? | One-way ANOVA | < 0.001 | eta² = 0.20 | Lowest: C (1.85), highest: B (3.13); significant |

## Open-ended suggestions (coded)

| Theme | Responses |
|---|---|
| No suggestion | 53 |
| Variety | 42 |
| Hygiene | 39 |
| Taste | 21 |
| Crowding | 19 |
| Price | 17 |
| Timings | 11 |
| Other | 8 |

## Recommendations

1. **Fix variety first.** It has the lowest score and is one of the most-ranked issues. A rotating 4-week menu with a student vote on one dish a week is cheap to try.
2. **Hygiene audit in Block C.** Block C mean 1.85 vs Other blocks 2.87: significant difference (Cohen's d = -1.08, p < 0.001). Start with plate washing and table cleaning between rushes.
3. **Target seniors.** 3rd and 4th years are less satisfied than juniors; collect a short follow-up on what changed for them (menu fatigue is the usual reason).
