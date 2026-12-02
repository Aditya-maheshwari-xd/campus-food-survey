"""Run the full analysis and write every output.

    python -m survey.run                                  # sample data
    python -m survey.run --input data/raw/responses.csv   # real Google Forms export

Outputs
  data/processed/clean_responses.csv     cleaned + coded data (also the Power BI source)
  reports/survey_analysis.xlsx           summary tables, cross-tabs, tests, clean data
  reports/figures/*.png                  charts
  reports/findings.md                    written findings and recommendations
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from . import analysis
from .clean import ATTRIBUTE_LABELS, FormatError, clean

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "data" / "raw" / "sample_responses.csv"
REPORTS = ROOT / "reports"
FIG = REPORTS / "figures"

GREEN, RED, GREY, BLUE = "#1f9d55", "#d64545", "#c4c9d4", "#2f6fed"


def chart_likert(dist: pd.DataFrame, path: Path) -> None:
    order = dist.assign(neg=dist[1] + dist[2]).sort_values("neg").index
    d = dist.loc[order]
    colors = ["#b42318", "#f97066", GREY, "#6ce9a6", "#039855"]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    left = -(d[1] + d[2] + d[3] / 2)
    for score, color in zip([1, 2, 3, 4, 5], colors):
        ax.barh(d.index, d[score], left=left, color=color, label=str(score), edgecolor="white", linewidth=0.5)
        left = left + d[score]
    ax.axvline(0, color="#555", lw=0.8)
    ax.set_xlabel("% of respondents  (← dissatisfied | satisfied →)")
    ax.set_title("How students rate the mess (1 = very dissatisfied, 5 = very satisfied)")
    ax.legend(title="Score", ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.2), frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def chart_issues(issues: pd.DataFrame, path: Path) -> None:
    d = issues.sort_values("weighted_score")
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.barh(d.index, d["weighted_score"], color=[RED if i >= len(d) - 2 else GREY for i in range(len(d))])
    for y, v in enumerate(d["weighted_score"]):
        ax.text(v + 5, y, str(v), va="center", fontsize=9)
    ax.set_title("What most needs to improve (rank-weighted: 1st=3, 2nd=2, 3rd=1)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def chart_hostel(df: pd.DataFrame, path: Path) -> None:
    d = df[df["hostel"] != "Day scholar"].groupby("hostel")[["hygiene", "overall"]].mean()
    fig, ax = plt.subplots(figsize=(6, 3.6))
    x = range(len(d))
    ax.bar([i - 0.2 for i in x], d["hygiene"], width=0.4, label="Hygiene", color=BLUE)
    ax.bar([i + 0.2 for i in x], d["overall"], width=0.4, label="Overall", color=GREY)
    ax.set_xticks(list(x), [f"Block {h}" for h in d.index])
    ax.set_ylim(1, 5)
    ax.set_ylabel("Mean score (1-5)")
    ax.set_title("Hygiene and overall rating by hostel block")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def chart_drivers(drivers: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(6, 4.2))
    ax.scatter(drivers["mean_score"], drivers["spearman_rho"], s=80, color=BLUE)
    for _, r in drivers.iterrows():
        ax.annotate(r["attribute"], (r["mean_score"], r["spearman_rho"]), xytext=(6, 4),
                    textcoords="offset points", fontsize=9)
    ax.axvline(drivers["mean_score"].mean(), color=GREY, ls="--")
    ax.axhline(drivers["spearman_rho"].mean(), color=GREY, ls="--")
    ax.set_xlabel("Current score (mean, 1-5)")
    ax.set_ylabel("Link to overall satisfaction (Spearman ρ)")
    ax.set_title("Priority matrix: top-left = fix first")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fmt_p(p: float, eq: bool = False) -> str:
    if p < 0.001:
        return "< 0.001"
    return f"= {p:.3f}" if eq else f"{p:.3f}"


def write_findings(df, log, scores, issues, tests, drivers, themes, is_sample: bool) -> str:
    overall = df["overall"]
    worst = scores[scores["attribute"] != "Overall"].iloc[0]
    best = scores[scores["attribute"] != "Overall"].iloc[-1]
    top_driver = drivers.iloc[0]
    lines = []
    if is_sample:
        lines += ["> **Note:** these findings come from the synthetic SAMPLE dataset in `data/raw/`, "
                  "not real survey responses. Run the pipeline on the real export to regenerate them.", ""]
    lines += [
        "# Campus Food Services Survey – Findings", "",
        "## Data", "",
        f"- Raw responses: {log.raw_rows}",
        f"- Duplicate submissions removed: {log.duplicates_removed}",
        f"- Straight-line responses removed: {log.straight_liners_removed}",
        f"- Ratings outside the 1-5 scale treated as skipped: {log.out_of_range_ratings}",
        f"- Skipped rating answers filled with the respondent's own mean: {log.missing_ratings_filled}",
        f"- **Responses analysed: {log.final_rows}**", "",
        "## Headline numbers", "",
        f"- Overall mess satisfaction: **{overall.mean():.2f} / 5**, "
        f"{(overall >= 4).mean():.0%} satisfied, {(overall <= 2).mean():.0%} dissatisfied",
        f"- Weakest area: **{worst['attribute']}** (mean {worst['mean']}, {worst['pct_dissatisfied']}% dissatisfied)",
        f"- Strongest area: **{best['attribute']}** (mean {best['mean']})",
        f"- Most-ranked issue to fix: **{issues.index[0]}**, followed by {issues.index[1]} and {issues.index[2]}",
        f"- Café value for money: {df['cafe_value'].mean():.2f} / 5",
        f"- Strongest driver of overall satisfaction: **{top_driver['attribute']}** (ρ = {top_driver['spearman_rho']})", "",
        "## Statistical tests (α = 0.05)", "",
        "| Question | Test | p-value | Effect size | Result |",
        "|---|---|---|---|---|",
    ]
    for t in tests:
        lines.append(f"| {t.name} | {t.test} | {fmt_p(t.p_value)} | {t.effect} | {t.conclusion} |")
    lines += ["", "## Open-ended suggestions (coded)", "",
              "| Theme | Responses |", "|---|---|"]
    for theme, n in themes.items():
        lines.append(f"| {theme} | {n} |")

    sig = {t.name: t for t in tests}
    hyg = sig["Is hygiene rated lower in Block C?"]
    lines += ["", "## Recommendations", "",
              f"1. **Fix {worst['attribute'].lower()} first.** It has the lowest score and is one of the "
              f"most-ranked issues. A rotating 4-week menu with a student vote on one dish a week is cheap to try.",
              f"2. **Hygiene audit in Block C.** {hyg.conclusion} ({hyg.effect}, p {fmt_p(hyg.p_value, eq=True)}). "
              "Start with plate washing and table cleaning between rushes."
              if hyg.significant else
              "2. **Regular hygiene checks across all blocks**, since hygiene is a top-ranked issue.",
              ("3. **Target seniors.** 3rd and 4th years are less satisfied than juniors; collect a short "
               "follow-up on what changed for them (menu fatigue is the usual reason)."
               if sig["Do juniors and seniors rate the mess differently?"].significant else
               "3. **Re-run the survey next semester** with the same questions to track whether changes work."),
              ""]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=SAMPLE)
    args = ap.parse_args()
    is_sample = args.input.resolve() == SAMPLE.resolve()

    FIG.mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "processed").mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(args.input)
    try:
        df, log = clean(raw)
    except FormatError as e:
        raise SystemExit(f"error: {args.input}: {e}")
    df.to_csv(ROOT / "data" / "processed" / "clean_responses.csv", index=False)

    scores = analysis.attribute_scores(df)
    dist = analysis.likert_distribution(df)
    issues = analysis.top_issues(df)
    tests = analysis.run_tests(df)
    drivers = analysis.driver_correlations(df)
    themes = df["suggestion_theme"].value_counts()

    chart_likert(dist, FIG / "likert_ratings.png")
    chart_issues(issues, FIG / "top_issues.png")
    chart_hostel(df, FIG / "hostel_hygiene.png")
    chart_drivers(drivers, FIG / "priority_matrix.png")

    with pd.ExcelWriter(REPORTS / "survey_analysis.xlsx", engine="xlsxwriter") as xl:
        if is_sample:
            pd.DataFrame({"note": ["SAMPLE DATA - synthetic responses for demonstration, not real survey results."]}) \
                .to_excel(xl, sheet_name="README", index=False)
        scores.to_excel(xl, sheet_name="Attribute scores", index=False)
        dist.to_excel(xl, sheet_name="Likert distribution (%)")
        analysis.crosstab_pct(df, "hostel").to_excel(xl, sheet_name="Hostel x satisfied (%)")
        analysis.crosstab_pct(df, "year").to_excel(xl, sheet_name="Year x satisfied (%)")
        analysis.by_group(df, "hostel").to_excel(xl, sheet_name="Means by hostel")
        analysis.by_group(df, "year").to_excel(xl, sheet_name="Means by year")
        issues.to_excel(xl, sheet_name="Top issues")
        drivers.to_excel(xl, sheet_name="Key drivers", index=False)
        pd.DataFrame([t.as_row() for t in tests]).to_excel(xl, sheet_name="Significance tests", index=False)
        themes.rename("responses").to_frame().to_excel(xl, sheet_name="Suggestion themes")
        df.to_excel(xl, sheet_name="Clean data", index=False)
        for ws in xl.sheets.values():
            ws.set_column(0, 12, 18)

    findings = write_findings(df, log, scores, issues, tests, drivers, themes, is_sample)
    (REPORTS / "findings.md").write_text(findings)
    print(findings)


if __name__ == "__main__":
    main()
