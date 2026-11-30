"""analysis.py - Member 2 (Maths).

Calculates statistics from the clean DataFrame.
SKELETON: analyze_performance() returns the SAMPLE results dict. Member 2 replaces the body.
"""
import pandas as pd

# Thresholds (fixed by the team agreement)
LOW_MARKS_PCT = 40
LOW_ATTENDANCE_PCT = 75
NEGATIVE_SLOPE = -2.0


def analyze_performance(df: pd.DataFrame) -> dict:
    """Analyse student performance.

    Args:
        df: the clean DataFrame returned by load_data (includes `percentage`).

    Returns:
        A dict with only plain Python types (no numpy types, no NaN) containing:
        n_students, n_subjects, n_assessments, subject_stats, correlation,
        class_trend, student_summary, thresholds.
    """
    # DUMMY value: the SAMPLE results dict from the agreement (df is not used yet)
    return {
        "n_students": 2,
        "n_subjects": 2,
        "n_assessments": 3,
        "subject_stats": {
            "Maths": {"mean": 68.5, "variance": 90.3, "std": 9.5, "n": 6},
            "Physics": {"mean": 55.0, "variance": 120.0, "std": 10.95, "n": 6},
        },
        "correlation": {"overall": 0.71, "by_subject": {"Maths": 0.8, "Physics": 0.6}},
        "class_trend": {
            "assessment_no": [1, 2, 3],
            "mean_percentage": [60.0, 62.5, 64.0],
            "slope": 2.0,
        },
        "student_summary": [
            {
                "student_id": "S001", "student_name": "Asha R",
                "avg_percentage": 74.0, "avg_attendance": 88.0, "trend_slope": 3.0,
                "needs_support": False, "reasons": [],
            },
            {
                "student_id": "S002", "student_name": "Ravi K",
                "avg_percentage": 38.0, "avg_attendance": 62.0, "trend_slope": -4.0,
                "needs_support": True,
                "reasons": ["Average below 40%", "Attendance below 75%", "Marks trending downward"],
            },
        ],
        "thresholds": {
            "low_marks_pct": LOW_MARKS_PCT,
            "low_attendance_pct": LOW_ATTENDANCE_PCT,
            "negative_slope": NEGATIVE_SLOPE,
        },
    }


if __name__ == "__main__":
    demo_results = analyze_performance(pd.DataFrame())
    print(list(demo_results.keys()))
