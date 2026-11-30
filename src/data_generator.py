"""Creates synthetic (fake) student data for EduTrack."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
SUBJECTS = ["Maths", "Physics", "Chemistry", "English"]
N_STUDENTS = 30
N_ASSESSMENTS = 4
MAX_MARKS = 100.0

# 30 synthetic names (first name + initial), one per student
NAMES = [
    "Asha R", "Ravi K", "Meera S", "Arjun P", "Divya N", "Karthik M",
    "Sneha B", "Rahul V", "Anjali T", "Vikram D", "Pooja G", "Suresh L",
    "Nisha C", "Manoj H", "Kavya J", "Deepak R", "Lakshmi A", "Naveen K",
    "Priya S", "Girish B", "Shreya M", "Harish N", "Tanvi P", "Rohan D",
    "Ishita V", "Mohan T", "Aditi K", "Sanjay G", "Bhavya L", "Yash C",
]


def generate_sample_data(seed: int = SEED) -> pd.DataFrame:
    """Build the clean synthetic dataset (30 students x 4 subjects x 4 assessments).

    Args:
        seed: random seed, so everyone gets exactly the same data.

    Returns:
        DataFrame with columns: student_id, student_name, subject,
        assessment_no, marks, max_marks, attendance_pct.
    """
    rng = np.random.default_rng(seed)  # one random generator, fixed seed

    # Give each student a "story": 6 improving, 6 declining, 6 low attendance, 12 normal
    profiles = ["improving"] * 6 + ["declining"] * 6 + ["low_attendance"] * 6 + ["normal"] * 12
    profiles = list(rng.permutation(profiles))  # shuffle so stories are spread out

    rows = []
    for i in range(N_STUDENTS):
        student_id = f"S{i + 1:03d}"  # S001, S002, ...
        profile = profiles[i]

        # Starting ability and attendance for this student
        ability = float(np.clip(rng.normal(62, 12), 35, 90))
        attendance = float(np.clip(rng.normal(86, 5), 70, 98))

        # Slope = how many marks per assessment the student gains (+) or loses (-)
        if profile == "improving":
            slope = rng.uniform(4, 7)
        elif profile == "declining":
            slope = -rng.uniform(4, 7)
        elif profile == "low_attendance":
            slope = rng.normal(-1, 1)
            attendance = rng.uniform(50, 72)  # clearly low
            ability -= 8                      # low attendance tends to lower marks
        else:
            slope = rng.normal(0, 1)

        for subject in SUBJECTS:
            subject_offset = rng.normal(0, 5)  # each subject is a bit easier/harder
            for a in range(1, N_ASSESSMENTS + 1):
                # centre the slope so the average stays near `ability`
                marks = ability + subject_offset + slope * (a - 2.5) + rng.normal(0, 4)
                att = attendance + rng.normal(0, 3)
                rows.append({
                    "student_id": student_id,
                    "student_name": NAMES[i],
                    "subject": subject,
                    "assessment_no": a,
                    "marks": round(float(np.clip(marks, 0, MAX_MARKS)), 1),
                    "max_marks": MAX_MARKS,
                    "attendance_pct": round(float(np.clip(att, 0, 100)), 1),
                })

    return pd.DataFrame(rows)


def save_sample_csv(path: str = "data/sample_students.csv") -> Path:
    """Generate the clean dataset and save it as a CSV file.

    Args:
        path: where to write the CSV.

    Returns:
        The Path of the saved file.
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)  # create data/ if missing
    generate_sample_data().to_csv(out, index=False)  # index=False: no extra index column
    return out



def generate_messy_data(seed: int = SEED) -> pd.DataFrame:
    """Build a deliberately MESSY copy of the sample data, for testing cleaning.

    Problems added (each one should be caught by load_data):
      - 3 rows with missing marks
      - 2 rows with missing student_id
      - 3 rows with marks > max_marks
      - 3 rows with negative marks
      - 3 rows with attendance_pct = 120
      - 4 exact duplicate rows
      - 3 rows with missing attendance_pct (these should be KEPT as NaN)

    Args:
        seed: random seed, so the mess is the same every time.

    Returns:
        A DataFrame with the same 7 columns as the clean data.
    """
    rng = np.random.default_rng(seed)
    df = generate_sample_data(seed).copy()  # copy so we never touch the clean data

    # Pick 21 different row positions, without repeating any
    picks = rng.choice(len(df), size=19, replace=False)

    # Each group of positions gets one kind of damage
    missing_marks = picks[0:3]
    missing_id = picks[3:5]
    too_high = picks[5:8]
    negative = picks[8:11]
    bad_attendance = picks[11:14]
    missing_attendance = picks[14:17]
    to_duplicate = picks[17:19]

    df.loc[missing_marks, "marks"] = np.nan             # NaN = "missing value"
    df.loc[missing_id, "student_id"] = np.nan
    df.loc[too_high, "marks"] = df.loc[too_high, "max_marks"] + 15  # above max
    df.loc[negative, "marks"] = -5.0
    df.loc[bad_attendance, "attendance_pct"] = 120.0
    df.loc[missing_attendance, "attendance_pct"] = np.nan

    # Add exact duplicates: copy some rows and stick them on the end
    extra = df.iloc[list(to_duplicate)]
    df = pd.concat([df, extra, extra], ignore_index=True)  # 2 rows x 2 copies = 4 duplicates

    return df


def save_messy_csv(path: str = "data/messy_students.csv") -> Path:
    """Generate the messy dataset and save it as a CSV file.

    Args:
        path: where to write the CSV.

    Returns:
        The Path of the saved file.
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    generate_messy_data().to_csv(out, index=False)
    return out


if __name__ == "__main__":
    saved = save_sample_csv()
    messy_saved = save_messy_csv()
    print(f"Saved {saved}")
    print(f"Saved {messy_saved}")
    messy = generate_messy_data()
    print("Messy shape:", messy.shape)
    print("Missing values per column:")
    print(messy.isna().sum())
    print("Duplicate rows:", messy.duplicated().sum())
