"""Descriptive stats, cross-tabs and significance tests."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .clean import ATTRIBUTE_LABELS, ATTRIBUTES, RATINGS

ALPHA = 0.05


@dataclass
class TestResult:
    name: str
    test: str
    statistic: float
    p_value: float
    effect: str
    conclusion: str

    @property
    def significant(self) -> bool:
        return self.p_value < ALPHA

    def as_row(self) -> dict:
        return {
            "question": self.name, "test": self.test, "statistic": round(self.statistic, 3),
            "p_value": round(self.p_value, 4), "significant": "Yes" if self.significant else "No",
            "effect_size": self.effect, "conclusion": self.conclusion,
        }


def attribute_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Mean, % satisfied (4-5) and % dissatisfied (1-2) for each rating question."""
    rows = []
    for c in RATINGS:
        s = df[c]
        rows.append({
            "attribute": ATTRIBUTE_LABELS.get(c, "Overall"),
            "mean": round(s.mean(), 2),
            "pct_satisfied": round(100 * (s >= 4).mean(), 1),
            "pct_dissatisfied": round(100 * (s <= 2).mean(), 1),
            "n": int(s.notna().sum()),
        })
    return pd.DataFrame(rows).sort_values("mean")


def likert_distribution(df: pd.DataFrame) -> pd.DataFrame:
    dist = pd.DataFrame({ATTRIBUTE_LABELS.get(c, "Overall"): df[c].value_counts(normalize=True)
                         for c in RATINGS}).T.fillna(0) * 100
    return dist.reindex(columns=[1, 2, 3, 4, 5], fill_value=0).round(1)


def crosstab_pct(df: pd.DataFrame, row: str, col: str = "satisfied") -> pd.DataFrame:
    return (pd.crosstab(df[row], df[col], normalize="index") * 100).round(1)


def by_group(df: pd.DataFrame, group: str) -> pd.DataFrame:
    return df.groupby(group)[ATTRIBUTES + ["overall"]].mean().round(2).rename(columns=ATTRIBUTE_LABELS)


def top_issues(df: pd.DataFrame) -> pd.DataFrame:
    """Weighted ranking score: 1st = 3 points, 2nd = 2, 3rd = 1."""
    points = pd.concat([
        df["rank_1"].value_counts() * 3,
        df["rank_2"].value_counts() * 2,
        df["rank_3"].value_counts() * 1,
    ], axis=1).fillna(0).sum(axis=1)
    first = df["rank_1"].value_counts()
    out = pd.DataFrame({"weighted_score": points.astype(int), "ranked_first": first}).fillna(0)
    out["ranked_first"] = out["ranked_first"].astype(int)
    out["pct_ranked_first"] = (100 * out["ranked_first"] / len(df)).round(1)
    return out.sort_values("weighted_score", ascending=False)


def cramers_v(table: pd.DataFrame, chi2: float) -> float:
    n = table.values.sum()
    k = min(table.shape) - 1
    return float(np.sqrt(chi2 / (n * k))) if k else 0.0


def chi_square(df: pd.DataFrame, row: str, col: str = "satisfied", name: str | None = None) -> TestResult:
    table = pd.crosstab(df[row], df[col])
    chi2, p, dof, expected = stats.chi2_contingency(table)
    v = cramers_v(table, chi2)
    note = "" if (expected >= 5).all() else " (some expected counts < 5, read with care)"
    concl = (f"Satisfaction differs by {row.replace('_', ' ')}" if p < ALPHA
             else f"No significant difference by {row.replace('_', ' ')}") + note
    return TestResult(name or f"{row} vs {col}", f"Chi-square (dof={dof})", chi2, p, f"Cramér's V = {v:.2f}", concl)


def welch_t(df: pd.DataFrame, group: str, a: str, b: str, value: str, name: str) -> TestResult:
    x = df.loc[df[group] == a, value].dropna()
    y = df.loc[df[group] == b, value].dropna()
    t, p = stats.ttest_ind(x, y, equal_var=False)
    pooled = np.sqrt(((len(x) - 1) * x.var() + (len(y) - 1) * y.var()) / (len(x) + len(y) - 2))
    d = (x.mean() - y.mean()) / pooled if pooled else 0.0
    concl = (f"{a} mean {x.mean():.2f} vs {b} {y.mean():.2f}: "
             + ("significant difference" if p < ALPHA else "difference not significant"))
    return TestResult(name, "Welch t-test", float(t), float(p), f"Cohen's d = {d:.2f}", concl)


def anova(df: pd.DataFrame, group: str, value: str, name: str) -> TestResult:
    groups = [g[value].dropna() for _, g in df.groupby(group)]
    f, p = stats.f_oneway(*groups)
    grand = df[value].mean()
    ss_between = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
    ss_total = ((df[value] - grand) ** 2).sum()
    eta = ss_between / ss_total if ss_total else 0.0
    means = df.groupby(group)[value].mean()
    concl = (f"Lowest: {means.idxmin()} ({means.min():.2f}), highest: {means.idxmax()} ({means.max():.2f}); "
             + ("significant" if p < ALPHA else "not significant"))
    return TestResult(name, "One-way ANOVA", float(f), float(p), f"eta² = {eta:.2f}", concl)


def driver_correlations(df: pd.DataFrame) -> pd.DataFrame:
    """Spearman correlation of each attribute with overall satisfaction (key driver analysis)."""
    rows = []
    for c in ATTRIBUTES:
        rho, p = stats.spearmanr(df[c], df["overall"])
        rows.append({"attribute": ATTRIBUTE_LABELS[c], "spearman_rho": round(rho, 3),
                     "p_value": round(p, 4), "mean_score": round(df[c].mean(), 2)})
    return pd.DataFrame(rows).sort_values("spearman_rho", ascending=False)


def run_tests(df: pd.DataFrame) -> list[TestResult]:
    hostel_df = df[df["hostel"] != "Day scholar"]
    return [
        chi_square(hostel_df, "hostel", name="Is satisfaction linked to hostel block?"),
        chi_square(df, "year_group", name="Is satisfaction linked to year of study?"),
        chi_square(df, "mess_plan", name="Is satisfaction linked to mess plan?"),
        welch_t(df, "year_group", "Junior (1st-2nd)", "Senior (3rd-4th)", "overall",
                "Do juniors and seniors rate the mess differently?"),
        welch_t(df.assign(block_c=np.where(df["hostel"] == "C", "Block C", "Other blocks")),
                "block_c", "Block C", "Other blocks", "hygiene",
                "Is hygiene rated lower in Block C?"),
        welch_t(df, "mess_plan", "Special", "Veg", "taste", "Does the Special plan taste better than Veg?"),
        anova(hostel_df, "hostel", "hygiene", "Does hygiene rating differ across blocks?"),
    ]
