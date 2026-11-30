"""EduTrack - analysis module (Member 2).

Public function:
    analyze_performance(df) -> dict

Input  : clean DataFrame from load_data (has a `percentage` column).
Output : a plain-Python dict (no numpy types, no NaN) - safe for json.dumps.
"""

from __future__ import annotations

import math
from typing import Optional

import numpy as np
import pandas as pd

# ---- Constants (fixed by the team agreement) ----
LOW_MARKS_PCT = 40
LOW_ATTENDANCE_PCT = 75
NEGATIVE_SLOPE = -2.0

MIN_ASSESSMENTS_FOR_TREND = 3


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _clean_float(value: object) -> Optional[float]:
    """Turn a numpy/pandas number into a plain Python float.

    NaN / inf / None become None, so the result works with json.dumps.
    """
    if value is None:
        return None
    number = float(value)  # numpy.float64 -> Python float
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def _mean(values: pd.Series) -> Optional[float]:
    """Mean of a Series, ignoring NaN. Returns None if nothing is left."""
    values = values.dropna()
    if values.empty:
        return None
    return _clean_float(values.mean())


def _slope(x: pd.Series, y: pd.Series) -> Optional[float]:
    """Least-squares slope of y against x.

    slope = sum((x - mean_x) * (y - mean_y)) / sum((x - mean_x) ** 2)

    Needs at least 3 points, otherwise returns None.
    """
    if len(x) < MIN_ASSESSMENTS_FOR_TREND:
        return None
    x_values = x.to_numpy(dtype=float)
    y_values = y.to_numpy(dtype=float)
    x_dev = x_values - x_values.mean()  # distance of each x from its mean
    y_dev = y_values - y_values.mean()
    denominator = float((x_dev ** 2).sum())
    if denominator == 0:  # all x equal -> slope undefined
        return None
    return _clean_float((x_dev * y_dev).sum() / denominator)


def _pearson(attendance: pd.Series, percentage: pd.Series) -> Optional[float]:
    """Pearson correlation between attendance and marks.

    r = sum(dx * dy) / sqrt(sum(dx^2) * sum(dy^2))

    Rows with missing attendance are ignored. Returns None when there are
    fewer than 2 pairs or when either side is constant (r is undefined).
    """
    pairs = pd.DataFrame({"a": attendance, "p": percentage}).dropna()
    if len(pairs) < 2:
        return None
    a_dev = pairs["a"].to_numpy(dtype=float) - pairs["a"].mean()
    p_dev = pairs["p"].to_numpy(dtype=float) - pairs["p"].mean()
    denominator = math.sqrt(float((a_dev ** 2).sum()) * float((p_dev ** 2).sum()))
    if denominator == 0:  # constant values -> no correlation can be computed
        return None
    return _clean_float((a_dev * p_dev).sum() / denominator)


# ---------------------------------------------------------------------------
# Parts of the result
# ---------------------------------------------------------------------------
def _subject_stats(df: pd.DataFrame) -> dict:
    """Mean, sample variance (ddof=1), std and count for each subject."""
    stats: dict = {}
    for subject, group in df.groupby("subject"):
        pct = group["percentage"]
        n = int(len(pct))
        # Sample variance needs 2+ values; with 1 value we report 0.0.
        variance = _clean_float(pct.var(ddof=1)) if n > 1 else 0.0
        std = _clean_float(pct.std(ddof=1)) if n > 1 else 0.0
        stats[str(subject)] = {
            "mean": _clean_float(pct.mean()),
            "variance": variance,
            "std": std,
            "n": n,
        }
    return stats


def _correlation(df: pd.DataFrame) -> dict:
    """Attendance vs percentage: overall and per subject."""
    by_subject = {
        str(subject): _pearson(group["attendance_pct"], group["percentage"])
        for subject, group in df.groupby("subject")
    }
    return {
        "overall": _pearson(df["attendance_pct"], df["percentage"]),
        "by_subject": by_subject,
    }


def _class_trend(df: pd.DataFrame) -> dict:
    """Average percentage per assessment number, plus the slope."""
    per_assessment = df.groupby("assessment_no")["percentage"].mean().sort_index()
    numbers = [int(n) for n in per_assessment.index]
    means = [float(m) for m in per_assessment.to_numpy()]
    slope = _slope(pd.Series(numbers), pd.Series(means))
    return {"assessment_no": numbers, "mean_percentage": means, "slope": slope}


def _student_summary(df: pd.DataFrame) -> list:
    """One entry per student with the needs_support rules applied."""
    summary: list = []
    for student_id, group in df.groupby("student_id"):
        avg_percentage = _mean(group["percentage"])
        avg_attendance = _mean(group["attendance_pct"])

        # Student's own trend: average percentage at each assessment_no.
        per_assessment = group.groupby("assessment_no")["percentage"].mean().sort_index()
        trend_slope = _slope(
            pd.Series(per_assessment.index), pd.Series(per_assessment.to_numpy())
        )

        reasons: list = []
        if avg_percentage is not None and avg_percentage < LOW_MARKS_PCT:
            reasons.append(f"Average below {LOW_MARKS_PCT}%")
        if avg_attendance is not None and avg_attendance < LOW_ATTENDANCE_PCT:
            reasons.append(f"Attendance below {LOW_ATTENDANCE_PCT}%")
        if trend_slope is not None and trend_slope < NEGATIVE_SLOPE:
            reasons.append("Marks trending downward")

        summary.append(
            {
                "student_id": str(student_id),
                "student_name": str(group["student_name"].iloc[0]),
                "avg_percentage": avg_percentage,
                "avg_attendance": avg_attendance,
                "trend_slope": trend_slope,
                "needs_support": len(reasons) > 0,
                "reasons": reasons,
            }
        )
    return summary


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------
def analyze_performance(df: pd.DataFrame) -> dict:
    """Analyse a clean student DataFrame.

    Args:
        df: clean DataFrame from load_data (must contain `percentage`).

    Returns:
        Dict in the team-agreed format (plain Python types only).
    """
    return {
        "n_students": int(df["student_id"].nunique()),
        "n_subjects": int(df["subject"].nunique()),
        "n_assessments": int(df["assessment_no"].nunique()),
        "subject_stats": _subject_stats(df),
        "correlation": _correlation(df),
        "class_trend": _class_trend(df),
        "student_summary": _student_summary(df),
        "thresholds": {
            "low_marks_pct": LOW_MARKS_PCT,
            "low_attendance_pct": LOW_ATTENDANCE_PCT,
            "negative_slope": NEGATIVE_SLOPE,
        },
    }


if __name__ == "__main__":
    # Small demo that runs without Streamlit.
    import json

    demo = pd.DataFrame(
        {
            "student_id": ["S001"] * 3 + ["S002"] * 3,
            "student_name": ["Asha R"] * 3 + ["Ravi K"] * 3,
            "subject": ["Maths"] * 6,
            "assessment_no": [1, 2, 3, 1, 2, 3],
            "marks": [50, 60, 70, 40, 30, 20],
            "max_marks": [100] * 6,
            "attendance_pct": [80, 85, 90, 70, 60, 50],
        }
    )
    demo["percentage"] = demo["marks"] / demo["max_marks"] * 100
    print(json.dumps(analyze_performance(demo), indent=2))