"""data_loader.py - Member 1 (Data).

Loads the student CSV, cleans it by the team rules, and reports what changed.
"""
from __future__ import annotations

from typing import IO

import pandas as pd

# The exact column names fixed in the team agreement
REQUIRED_COLUMNS = [
    "student_id", "student_name", "subject", "assessment_no",
    "marks", "max_marks", "attendance_pct",
]


def _read_and_check(file: str | IO) -> pd.DataFrame:
    """Read a CSV and make sure it is usable.

    Args:
        file: a file path (str) OR a file-like object (e.g. Streamlit upload).

    Returns:
        The raw DataFrame with only the required columns.

    Raises:
        ValueError: if the file is empty, unreadable, or has missing columns.
    """
    try:
        # student_id is read as text so "S001" stays "S001"
        df = pd.read_csv(file, dtype={"student_id": str})
    except pd.errors.EmptyDataError:
        raise ValueError("The file is empty. Please upload a CSV with student data.")
    except pd.errors.ParserError:
        raise ValueError("The file could not be read as a CSV. Please check its format.")

    # Remove accidental spaces in column names, e.g. " marks" -> "marks"
    df.columns = df.columns.str.strip()

    # A file with a header row but no data rows is also "empty"
    if df.empty:
        raise ValueError("The file has no data rows. Please upload a CSV with student data.")

    # Find which required columns are not in the file
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"The file is missing required columns: {', '.join(missing)}")

    return df[REQUIRED_COLUMNS]  # keep only the needed columns, in the agreed order


def _drop_rows(df: pd.DataFrame, bad_rows: pd.Series, message: str,
               issues: list[str]) -> pd.DataFrame:
    """Remove the rows marked True in `bad_rows` and note it in `issues`.

    Args:
        df: the DataFrame to clean.
        bad_rows: True/False per row; True means "drop this row".
        message: plain-words reason, e.g. "missing marks".
        issues: the list of report messages (we add to it).

    Returns:
        The DataFrame without the bad rows.
    """
    count = int(bad_rows.sum())  # how many rows are bad
    if count > 0:
        issues.append(f"Dropped {count} row(s): {message}.")
    return df[~bad_rows]  # ~ means "NOT": keep only the good rows


def load_data(file: str | IO) -> tuple[pd.DataFrame, dict]:
    """Load and clean the student marks CSV.

    Args:
        file: a file path (str) OR a file-like object (e.g. a Streamlit upload).

    Returns:
        (clean_df, report) where clean_df has the CSV columns plus `percentage`, and
        report = {"rows_read": int, "rows_kept": int, "rows_dropped": int, "issues": list[str]}.

    Raises:
        ValueError: if required columns are missing or the file is empty.
    """
    df = _read_and_check(file)
    rows_read = len(df)
    issues: list[str] = []

    # Rule 1: drop exact duplicate rows (keeps the first copy)
    df = _drop_rows(df, df.duplicated(), "exact duplicate rows", issues)

    # Text columns: strip spaces, and treat blank text as missing
    for col in ["student_id", "subject"]:
        df[col] = df[col].astype("string").str.strip()
        df[col] = df[col].replace("", pd.NA)

    # Number columns: anything that is not a number (e.g. "abc") becomes NaN
    for col in ["marks", "max_marks", "attendance_pct"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Rule 2: drop rows missing student_id, subject, marks or max_marks
    missing = df[["student_id", "subject", "marks", "max_marks"]].isna().any(axis=1)
    df = _drop_rows(df, missing,
                    "missing student_id, subject, marks or max_marks", issues)

    # Rule 3: drop impossible marks
    bad_marks = (df["marks"] < 0) | (df["marks"] > df["max_marks"]) | (df["max_marks"] <= 0)
    df = _drop_rows(df, bad_marks,
                    "invalid marks (negative, above max_marks, or max_marks <= 0)", issues)

    # Rule 4: drop attendance outside 0-100 (a MISSING attendance is allowed)
    att = df["attendance_pct"]
    bad_att = att.notna() & ((att < 0) | (att > 100))
    df = _drop_rows(df, bad_att, "attendance_pct outside 0-100", issues)

    # Missing attendance is kept as NaN, but we mention it in the report
    n_missing_att = int(df["attendance_pct"].isna().sum())
    if n_missing_att > 0:
        issues.append(f"Kept {n_missing_att} row(s) with missing attendance_pct "
                      "(ignored in attendance calculations).")

    # Make the text columns normal Python strings again
    df["student_id"] = df["student_id"].astype(str)
    df["subject"] = df["subject"].astype(str)

    # New column: percentage = marks / max_marks * 100
    df["percentage"] = df["marks"] / df["max_marks"] * 100

    df = df.reset_index(drop=True)  # renumber rows 0, 1, 2, ...

    report = {
        "rows_read": rows_read,
        "rows_kept": len(df),
        "rows_dropped": rows_read - len(df),
        "issues": issues,
    }
    return df, report


if __name__ == "__main__":
    # Demo 1: the clean sample file should lose nothing
    clean, rep = load_data("data/sample_students.csv")
    print("SAMPLE FILE:", rep)
    print(clean.head())

    # Demo 2: the messy file should lose some rows
    clean, rep = load_data("data/messy_students.csv")
    print("\nMESSY FILE:")
    print(f"Read {rep['rows_read']}, kept {rep['rows_kept']}, dropped {rep['rows_dropped']}")
    for line in rep["issues"]:
        print(" -", line)
