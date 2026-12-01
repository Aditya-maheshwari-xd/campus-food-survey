"""Generate a SAMPLE response file in the same format as the Google Forms export.

This is synthetic data so the pipeline can be run and tested by anyone. It is
NOT the real survey data. To analyse real responses, export the form to
data/raw/responses.csv and run the pipeline with --input data/raw/responses.csv.

The generator deliberately includes the messy things real exports have:
inconsistent spellings of hostel names, blank answers, duplicate submissions
and a few "straight-liners" who gave the same answer to every rating question.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "raw" / "sample_responses.csv"

LIKERT = ["Taste of food", "Variety in the weekly menu", "Hygiene and cleanliness", "Portion size",
          "Meal timings", "Behaviour of mess staff", "Value for money"]
ISSUES = ["Taste", "Variety", "Hygiene", "Price", "Timings", "Crowding"]
HOSTEL_SPELLINGS = {
    "A": ["A Block", "A block", "Block A", "a"],
    "B": ["B Block", "B block", "Block B", "b blk"],
    "C": ["C Block", "C block", "Block C", "C"],
    "D": ["D Block", "D block", "Block D"],
    "Day scholar": ["Day scholar", "Dayscholar", "day scholar"],
}
SUGGESTIONS = {
    "Variety": ["Please rotate the menu more, same dishes every week", "More variety in breakfast",
                "Add south and north Indian options on alternate days"],
    "Hygiene": ["Plates are sometimes wet and not clean", "Clean the tables more often",
                "Hygiene in the serving area needs improvement"],
    "Taste": ["Food is too oily", "Less spicy curries please", "Rice is often undercooked"],
    "Price": ["Cafe is too expensive for students", "Reduce cafe prices or add combo meals"],
    "Timings": ["Extend dinner timing till 10 pm", "Breakfast closes too early before 8 am classes"],
    "Crowding": ["Too crowded at lunch, add more counters", "Long queues at 1 pm"],
    "None": ["", "", "Nothing", "Good overall", "NA"],
}


def clip(x):
    return int(np.clip(round(x), 1, 5))


def generate(n: int = 214, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    start = datetime(2026, 9, 15, 9, 0)
    rows = []
    for i in range(n):
        hostel = rng.choice(["A", "B", "C", "D", "Day scholar"], p=[0.26, 0.24, 0.22, 0.2, 0.08])
        year = int(rng.choice([1, 2, 3, 4], p=[0.3, 0.27, 0.23, 0.2]))
        plan = rng.choice(["Veg", "Non-veg", "Special"], p=[0.45, 0.4, 0.15])

        # Built-in patterns the analysis should be able to detect:
        # block C has worse hygiene, seniors are more critical, special plan tastes better.
        base = 3.2 - 0.25 * (year - 1) + rng.normal(0, 0.5)
        hygiene_penalty = 1.0 if hostel == "C" else 0.0
        taste_bonus = 0.6 if plan == "Special" else 0.0

        scores = {
            "Taste of food": clip(base + taste_bonus + rng.normal(0, 0.8)),
            "Variety in the weekly menu": clip(base - 0.6 + rng.normal(0, 0.8)),
            "Hygiene and cleanliness": clip(base - hygiene_penalty + rng.normal(0, 0.8)),
            "Portion size": clip(base + 0.5 + rng.normal(0, 0.7)),
            "Meal timings": clip(base + 0.2 + rng.normal(0, 0.9)),
            "Behaviour of mess staff": clip(base + 0.7 + rng.normal(0, 0.7)),
            "Value for money": clip(base - 0.2 + rng.normal(0, 0.8)),
        }
        overall = clip(np.mean(list(scores.values())) + rng.normal(0, 0.5))

        ranked = list(rng.choice(ISSUES, size=3, replace=False,
                                 p=[0.2, 0.25, 0.25 if hostel != "C" else 0.35, 0.12, 0.08, 0.1][:6] /
                                 np.sum([0.2, 0.25, 0.25 if hostel != "C" else 0.35, 0.12, 0.08, 0.1])))
        theme = ranked[0] if rng.random() < 0.7 else "None"

        row = {
            "Timestamp": (start + timedelta(minutes=int(rng.integers(0, 60 * 24 * 14)))).strftime("%d/%m/%Y %H:%M:%S"),
            "Which hostel block do you stay in?": rng.choice(HOSTEL_SPELLINGS[hostel]),
            "Which year are you in?": f"{year}{['st', 'nd', 'rd', 'th'][year - 1]} year",
            "Which mess plan are you on?": plan,
            "On a typical day, how many meals do you eat in the mess?": int(rng.choice([0, 1, 2, 3], p=[0.05, 0.15, 0.4, 0.4])) if hostel != "Day scholar" else int(rng.choice([0, 1], p=[0.6, 0.4])),
            **scores,
            "Overall, how satisfied are you with the mess?": overall,
            "How many times a week do you buy food at a campus cafe?": rng.choice(["0", "1-2", "3-5", "6+"], p=[0.1, 0.4, 0.35, 0.15]),
            "How would you rate cafe prices compared to the quality you get?": clip(2.4 + rng.normal(0, 0.9)),
            "Rank the top 3 things that most need to improve [1st]": ranked[0],
            "Rank the top 3 things that most need to improve [2nd]": ranked[1],
            "Rank the top 3 things that most need to improve [3rd]": ranked[2],
            "Any suggestion for the mess or cafe?": rng.choice(SUGGESTIONS[theme]),
        }
        rows.append(row)

    df = pd.DataFrame(rows)

    # Messiness: blanks, straight-liners, duplicates.
    for col in LIKERT[:3]:
        df.loc[rng.choice(n, 3, replace=False), col] = np.nan
    for idx in rng.choice(n, 4, replace=False):
        df.loc[idx, LIKERT + ["Overall, how satisfied are you with the mess?"]] = 5
    dupes = df.sample(4, random_state=seed)
    df = pd.concat([df, dupes]).sort_values("Timestamp").reset_index(drop=True)
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=214)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df = generate(args.n, args.seed)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df)} SAMPLE rows to {OUT}")


if __name__ == "__main__":
    main()
