"""Clean and code the raw Google Forms export.

Steps
1. Check every expected question is present, then rename long question text to short column names.
2. Standardise hostel names ("Block A", "a", "A block" -> "A") and year ("2nd year" -> 2).
3. Remove exact duplicate submissions (same answers submitted twice).
4. Treat ratings outside 1-5 as skipped answers.
5. Flag straight-liners (identical answer on all 8 rating questions) and drop them.
6. Code open-ended suggestions into themes with keyword rules.
7. Derive: mess_index (mean of 7 attributes) and satisfied (overall >= 4).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

RENAME = {
    "Timestamp": "timestamp",
    "Which hostel block do you stay in?": "hostel",
    "Which year are you in?": "year",
    "Which mess plan are you on?": "mess_plan",
    "On a typical day, how many meals do you eat in the mess?": "meals_per_day",
    "Taste of food": "taste",
    "Variety in the weekly menu": "variety",
    "Hygiene and cleanliness": "hygiene",
    "Portion size": "portion",
    "Meal timings": "timings",
    "Behaviour of mess staff": "staff",
    "Value for money": "value",
    "Overall, how satisfied are you with the mess?": "overall",
    "How many times a week do you buy food at a campus cafe?": "cafe_visits",
    "How would you rate cafe prices compared to the quality you get?": "cafe_value",
    "Rank the top 3 things that most need to improve [1st]": "rank_1",
    "Rank the top 3 things that most need to improve [2nd]": "rank_2",
    "Rank the top 3 things that most need to improve [3rd]": "rank_3",
    "Any suggestion for the mess or cafe?": "suggestion",
}

ATTRIBUTES = ["taste", "variety", "hygiene", "portion", "timings", "staff", "value"]
RATINGS = ATTRIBUTES + ["overall"]
ATTRIBUTE_LABELS = {
    "taste": "Taste", "variety": "Variety", "hygiene": "Hygiene", "portion": "Portion size",
    "timings": "Timings", "staff": "Staff behaviour", "value": "Value for money",
}

THEMES = {
    "Variety": r"variety|rotate|menu|same dish|options",
    "Hygiene": r"hygien|clean|wet|dirty|plates|tables",
    "Taste": r"oily|spicy|taste|undercooked|salt|bland",
    "Price": r"expensive|price|cheap|combo|cost",
    "Timings": r"timing|early|late|till|close",
    "Crowding": r"crowd|queue|counter|rush",
}


@dataclass
class CleaningLog:
    raw_rows: int = 0
    duplicates_removed: int = 0
    straight_liners_removed: int = 0
    missing_ratings_filled: int = 0
    out_of_range_ratings: int = 0
    final_rows: int = 0
    notes: list[str] = field(default_factory=list)


def standardise_hostel(value) -> str | float:
    if pd.isna(value):
        return np.nan
    v = str(value).strip().lower()
    if "day" in v:
        return "Day scholar"
    m = re.search(r"\b([a-d])\b", v.replace("block", " ").replace("blk", " "))
    return m.group(1).upper() if m else np.nan


def standardise_year(value) -> float:
    m = re.search(r"[1-4]", str(value))
    return float(m.group()) if m else np.nan


def code_theme(text) -> str:
    if pd.isna(text) or not str(text).strip() or str(text).strip().lower() in {"na", "nothing", "none", "nil"}:
        return "No suggestion"
    t = str(text).lower()
    for theme, pattern in THEMES.items():
        if re.search(pattern, t):
            return theme
    return "Other"


class FormatError(ValueError):
    """The input file doesn't look like an export of this survey's Google Form."""


def check_columns(raw: pd.DataFrame) -> None:
    """Fail early, naming every question that is missing from the export.

    Google Forms uses the question text as the column header, so editing a
    question in the form silently changes the header. Without this check the
    pipeline stops with a bare pandas KeyError.
    """
    headers = {str(c).strip() for c in raw.columns}
    missing = [q for q in RENAME if q not in headers]
    if missing:
        listed = "\n".join(f"  - {q}" for q in missing)
        raise FormatError(
            f"{len(missing)} expected question(s) not found in the input file:\n{listed}\n"
            "Check that the file is the Google Forms CSV export and that the question "
            "text matches survey/questionnaire.md."
        )


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, CleaningLog]:
    log = CleaningLog(raw_rows=len(raw))
    raw = raw.rename(columns=lambda c: str(c).strip())
    check_columns(raw)
    df = raw.rename(columns=RENAME)[list(RENAME.values())].copy()

    before = len(df)
    df = df.drop_duplicates(subset=[c for c in df.columns if c != "timestamp"])
    log.duplicates_removed = before - len(df)

    df["timestamp"] = pd.to_datetime(df["timestamp"], dayfirst=True, errors="coerce")
    df["hostel"] = df["hostel"].map(standardise_hostel)
    df["year"] = df["year"].map(standardise_year).astype("Int64")
    df["cafe_visits"] = df["cafe_visits"].astype(str).str.strip()

    for c in RATINGS + ["cafe_value", "meals_per_day"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    # Ratings are on a 1-5 scale. Anything else (a typo in a merged sheet, a 0
    # for "not applicable") is treated as a skipped answer rather than averaged in.
    scale = RATINGS + ["cafe_value"]
    bad = df[scale].notna() & ~df[scale].isin([1, 2, 3, 4, 5])
    log.out_of_range_ratings = int(bad.sum().sum())
    df[scale] = df[scale].mask(bad)

    straight = df[RATINGS].nunique(axis=1, dropna=True).eq(1) & df[RATINGS].notna().all(axis=1)
    log.straight_liners_removed = int(straight.sum())
    df = df[~straight]

    # A few skipped rating questions: fill with that respondent's own average,
    # so one blank doesn't drop the whole response.
    missing = df[ATTRIBUTES].isna()
    log.missing_ratings_filled = int(missing.sum().sum())
    row_mean = df[ATTRIBUTES].mean(axis=1).round()
    for c in ATTRIBUTES:
        df[c] = df[c].fillna(row_mean)

    df = df.dropna(subset=["hostel", "year", "overall"])
    df["mess_index"] = df[ATTRIBUTES].mean(axis=1).round(2)
    df["satisfied"] = np.where(df["overall"] >= 4, "Satisfied", "Not satisfied")
    df["suggestion_theme"] = df["suggestion"].map(code_theme)
    df["year_group"] = np.where(df["year"] <= 2, "Junior (1st-2nd)", "Senior (3rd-4th)")

    df = df.reset_index(drop=True)
    df.insert(0, "response_id", range(1, len(df) + 1))
    log.final_rows = len(df)
    return df, log
