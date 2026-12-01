import numpy as np
import pandas as pd
import pytest

from survey import analysis
from survey.clean import clean, code_theme, standardise_hostel, standardise_year
from survey.sample_data import generate


@pytest.fixture(scope="module")
def cleaned():
    return clean(generate(n=214, seed=7))


@pytest.mark.parametrize("raw,expected", [
    ("Block A", "A"), ("a", "A"), ("b blk", "B"), ("C block", "C"), ("Dayscholar", "Day scholar"),
])
def test_hostel_names_are_standardised(raw, expected):
    assert standardise_hostel(raw) == expected


def test_unknown_hostel_is_missing():
    assert pd.isna(standardise_hostel("Z tower"))


def test_year_parsing():
    assert standardise_year("3rd year") == 3
    assert pd.isna(standardise_year("PhD"))


@pytest.mark.parametrize("text,theme", [
    ("Plates are sometimes wet", "Hygiene"),
    ("Too crowded at lunch", "Crowding"),
    ("Cafe is too expensive", "Price"),
    ("NA", "No suggestion"),
    ("", "No suggestion"),
    ("Play music in the mess", "Other"),
])
def test_suggestion_coding(text, theme):
    assert code_theme(text) == theme


def test_cleaning_removes_duplicates_and_straight_liners(cleaned):
    df, log = cleaned
    assert log.duplicates_removed == 4
    assert log.straight_liners_removed >= 1
    assert log.final_rows == len(df)
    assert df["response_id"].is_unique


def test_clean_data_has_no_missing_ratings(cleaned):
    df, _ = cleaned
    assert df[["taste", "variety", "hygiene", "overall"]].notna().all().all()
    assert df["taste"].between(1, 5).all()


def test_issue_ranking_weights():
    df = pd.DataFrame({"rank_1": ["Taste", "Taste"], "rank_2": ["Price", "Hygiene"], "rank_3": ["Hygiene", "Price"]})
    out = analysis.top_issues(df)
    assert out.loc["Taste", "weighted_score"] == 6
    assert out.loc["Price", "weighted_score"] == 3
    assert out.index[0] == "Taste"


def test_chi_square_detects_a_clear_difference():
    df = pd.DataFrame({"g": ["x"] * 50 + ["y"] * 50,
                       "satisfied": ["Satisfied"] * 45 + ["Not satisfied"] * 5 + ["Satisfied"] * 5 + ["Not satisfied"] * 45})
    assert analysis.chi_square(df, "g").significant


def test_t_test_no_difference_for_same_distribution():
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"g": ["a"] * 100 + ["b"] * 100, "v": rng.normal(3, 1, 200)})
    assert not analysis.welch_t(df, "g", "a", "b", "v", "same").significant


def test_sample_data_pattern_is_found(cleaned):
    """The generator makes Block C hygiene worse; the analysis should pick that up."""
    df, _ = cleaned
    names = {t.name: t for t in analysis.run_tests(df)}
    assert names["Is hygiene rated lower in Block C?"].significant
