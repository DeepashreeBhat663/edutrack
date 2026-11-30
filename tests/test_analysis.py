"""Tests for src/analysis.py. Run with:  python -m pytest tests/test_analysis.py -v"""

import json
import math

import numpy as np
import pandas as pd
import pytest

from src.analysis import analyze_performance


def make_df(rows: list) -> pd.DataFrame:
    """Build a clean-style DataFrame from (id, name, subject, no, marks, att) rows."""
    df = pd.DataFrame(
        rows,
        columns=["student_id", "student_name", "subject", "assessment_no", "marks", "attendance_pct"],
    )
    df["max_marks"] = 100.0
    df["percentage"] = df["marks"] / df["max_marks"] * 100
    return df


@pytest.fixture
def tiny_df() -> pd.DataFrame:
    # S001 improves (50,60,70); S002 drops (40,30,20).
    return make_df(
        [
            ("S001", "Asha R", "Maths", 1, 50, 80),
            ("S001", "Asha R", "Maths", 2, 60, 85),
            ("S001", "Asha R", "Maths", 3, 70, 90),
            ("S002", "Ravi K", "Maths", 1, 40, 70),
            ("S002", "Ravi K", "Maths", 2, 30, 60),
            ("S002", "Ravi K", "Maths", 3, 20, 50),
        ]
    )


def test_counts(tiny_df):
    r = analyze_performance(tiny_df)
    assert (r["n_students"], r["n_subjects"], r["n_assessments"]) == (2, 1, 3)


def test_subject_stats_hand_calculated(tiny_df):
    # mean = 45; squared deviations sum to 1750; sample variance = 1750 / 5 = 350
    s = analyze_performance(tiny_df)["subject_stats"]["Maths"]
    assert s["mean"] == pytest.approx(45.0)
    assert s["variance"] == pytest.approx(350.0)
    assert s["std"] == pytest.approx(math.sqrt(350))
    assert s["n"] == 6


def test_subject_stats_match_numpy(tiny_df):
    s = analyze_performance(tiny_df)["subject_stats"]["Maths"]
    pct = tiny_df["percentage"].to_numpy()
    assert s["variance"] == pytest.approx(np.var(pct, ddof=1))
    assert s["std"] == pytest.approx(np.std(pct, ddof=1))


def test_correlation_matches_numpy(tiny_df):
    r = analyze_performance(tiny_df)["correlation"]
    expected = np.corrcoef(tiny_df["attendance_pct"], tiny_df["percentage"])[0, 1]
    assert r["overall"] == pytest.approx(expected)
    assert r["by_subject"]["Maths"] == pytest.approx(expected)


def test_class_trend_hand_calculated(tiny_df):
    # class mean at each assessment = 45, 45, 45 -> slope 0
    t = analyze_performance(tiny_df)["class_trend"]
    assert t["assessment_no"] == [1, 2, 3]
    assert t["mean_percentage"] == pytest.approx([45.0, 45.0, 45.0])
    assert t["slope"] == pytest.approx(0.0)


def test_student_slopes_and_support(tiny_df):
    students = {s["student_id"]: s for s in analyze_performance(tiny_df)["student_summary"]}
    asha, ravi = students["S001"], students["S002"]

    assert asha["avg_percentage"] == pytest.approx(60.0)
    assert asha["avg_attendance"] == pytest.approx(85.0)
    assert asha["trend_slope"] == pytest.approx(10.0)
    assert asha["needs_support"] is False
    assert asha["reasons"] == []

    assert ravi["avg_percentage"] == pytest.approx(30.0)
    assert ravi["avg_attendance"] == pytest.approx(60.0)
    assert ravi["trend_slope"] == pytest.approx(-10.0)
    assert ravi["needs_support"] is True
    assert ravi["reasons"] == [
        "Average below 40%",
        "Attendance below 75%",
        "Marks trending downward",
    ]


def test_trend_none_with_fewer_than_3_assessments():
    df = make_df(
        [
            ("S001", "Asha R", "Maths", 1, 50, 80),
            ("S001", "Asha R", "Maths", 2, 60, 85),
        ]
    )
    r = analyze_performance(df)
    assert r["class_trend"]["slope"] is None
    assert r["student_summary"][0]["trend_slope"] is None


def test_constant_values_give_none_not_nan():
    df = make_df(
        [
            ("S001", "Asha R", "Maths", 1, 50, 80),
            ("S001", "Asha R", "Maths", 2, 60, 80),  # attendance constant
            ("S001", "Asha R", "Maths", 3, 70, 80),
        ]
    )
    assert analyze_performance(df)["correlation"]["overall"] is None


def test_missing_attendance_is_ignored():
    df = make_df(
        [
            ("S001", "Asha R", "Maths", 1, 50, np.nan),
            ("S001", "Asha R", "Maths", 2, 60, 80),
            ("S001", "Asha R", "Maths", 3, 70, 90),
        ]
    )
    s = analyze_performance(df)["student_summary"][0]
    assert s["avg_attendance"] == pytest.approx(85.0)  # (80 + 90) / 2


def test_all_attendance_missing_gives_none():
    df = make_df(
        [
            ("S001", "Asha R", "Maths", 1, 50, np.nan),
            ("S001", "Asha R", "Maths", 2, 60, np.nan),
            ("S001", "Asha R", "Maths", 3, 70, np.nan),
        ]
    )
    r = analyze_performance(df)
    assert r["student_summary"][0]["avg_attendance"] is None
    assert r["correlation"]["overall"] is None


def test_result_is_json_safe_and_plain_types(tiny_df):
    r = analyze_performance(tiny_df)
    json.dumps(r, allow_nan=False)  # raises if numpy types or NaN sneak in
    assert type(r["n_students"]) is int
    assert type(r["subject_stats"]["Maths"]["mean"]) is float
    assert type(r["student_summary"][0]["needs_support"]) is bool