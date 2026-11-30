"""data_loader.py - Member 1 (Data).

Loads the student CSV and cleans it.
SKELETON: load_data() currently returns dummy data. Member 1 replaces the body with real logic.
"""
from typing import IO

import pandas as pd


def load_data(file: str | IO) -> tuple[pd.DataFrame, dict]:
    """Load and clean the student marks CSV.

    Args:
        file: a file path (str) OR a file-like object (e.g. a Streamlit upload).

    Returns:
        (clean_df, report) where clean_df has the CSV columns plus `percentage`, and
        report = {"rows_read": int, "rows_kept": int, "rows_dropped": int, "issues": list[str]}.

    Raises:
        ValueError: (real version) if required columns are missing or the file is empty.
    """
    # DUMMY rows in the agreed format (the `file` argument is not read yet)
    rows = [
        ("S001", "Asha R", "Maths", 1, 72.0, 100.0, 88.0),
        ("S001", "Asha R", "Maths", 2, 65.0, 100.0, 85.0),
        ("S001", "Asha R", "Maths", 3, 80.0, 100.0, 90.0),
        ("S001", "Asha R", "Physics", 1, 70.0, 100.0, 88.0),
        ("S001", "Asha R", "Physics", 2, 74.0, 100.0, 87.0),
        ("S001", "Asha R", "Physics", 3, 78.0, 100.0, 89.0),
        ("S002", "Ravi K", "Maths", 1, 45.0, 100.0, 62.0),
        ("S002", "Ravi K", "Maths", 2, 38.0, 100.0, 60.0),
        ("S002", "Ravi K", "Maths", 3, 30.0, 100.0, 64.0),
        ("S002", "Ravi K", "Physics", 1, 40.0, 100.0, 63.0),
        ("S002", "Ravi K", "Physics", 2, 35.0, 100.0, 61.0),
        ("S002", "Ravi K", "Physics", 3, 32.0, 100.0, 62.0),
    ]
    columns = ["student_id", "student_name", "subject", "assessment_no",
               "marks", "max_marks", "attendance_pct"]
    df = pd.DataFrame(rows, columns=columns)
    # percentage = marks / max_marks * 100 (added after cleaning)
    df["percentage"] = df["marks"] / df["max_marks"] * 100

    report = {"rows_read": 12, "rows_kept": 12, "rows_dropped": 0, "issues": []}
    return df, report


if __name__ == "__main__":
    demo_df, demo_report = load_data("data/sample_students.csv")
    print(demo_df.head())
    print(demo_report)
