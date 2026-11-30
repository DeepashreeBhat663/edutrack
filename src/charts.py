"""EduTrack charts (Member 3).

Two public functions, exactly as in the team agreement:

    create_charts(df, results)              -> dict of 4 matplotlib Figures
    create_student_trend_chart(df, student_id) -> one matplotlib Figure

We build Figure objects directly (not with plt.figure) so nothing is kept in
global state, and we never call plt.show(). Streamlit displays them with
st.pyplot(fig).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

# Readable colours (colour-blind friendly blues/oranges first).
COLOR_MAIN = "#2a6fdb"
COLOR_ORANGE = "#e07b00"
COLOR_WARN = "#d9534f"
COLOR_GREY = "#6b7280"
PALETTE = ["#2a6fdb", "#e07b00", "#2e8b57", "#8e44ad",
           "#c0392b", "#16a085", "#7f8c8d", "#d4ac0d"]


# ----------------------------------------------------------------------------
# Small private helpers
# ----------------------------------------------------------------------------
def _new_figure() -> tuple[Figure, Axes]:
    """Create an empty Figure with one Axes (one drawing area).

    Figure(...) is used instead of plt.figure(...) so no global state is kept.
    layout="constrained" stops labels from being cut off.
    """
    fig = Figure(figsize=(7, 4.2), layout="constrained")
    ax = fig.subplots()
    return fig, ax


def _label(ax: Axes, title: str, xlabel: str, ylabel: str) -> None:
    """Set the title and both axis labels (every chart must have them)."""
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)


def _show_message(ax: Axes, text: str) -> None:
    """Write a grey message in the middle of an empty chart."""
    ax.text(0.5, 0.5, text, ha="center", va="center",
            transform=ax.transAxes, color=COLOR_GREY)
    ax.set_xticks([])
    ax.set_yticks([])


# ----------------------------------------------------------------------------
# The four dashboard charts
# ----------------------------------------------------------------------------
def _subject_means_chart(results: dict) -> Figure:
    """Bar chart: mean percentage of each subject."""
    fig, ax = _new_figure()
    _label(ax, "Average Marks by Subject", "Subject", "Mean percentage (%)")

    stats = results.get("subject_stats", {})
    if not stats:
        _show_message(ax, "No subject statistics available")
        return fig

    subjects = list(stats.keys())
    means = [stats[s]["mean"] for s in subjects]
    bars = ax.bar(subjects, means, color=COLOR_MAIN)
    ax.bar_label(bars, fmt="%.1f", padding=2)  # number on top of each bar
    ax.set_ylim(0, 100)

    # Dashed line showing the "may need support" marks threshold.
    low = results.get("thresholds", {}).get("low_marks_pct")
    if low is not None:
        ax.axhline(low, color=COLOR_WARN, linestyle="--", linewidth=1,
                   label=f"Support threshold ({low}%)")
        ax.legend(loc="upper right")
    return fig


def _subject_variance_chart(results: dict) -> Figure:
    """Bar chart: sample variance of each subject (how spread out marks are)."""
    fig, ax = _new_figure()
    _label(ax, "Spread of Marks by Subject (Variance)", "Subject",
           "Sample variance (percentage points squared)")

    stats = results.get("subject_stats", {})
    if not stats:
        _show_message(ax, "No subject statistics available")
        return fig

    subjects = list(stats.keys())
    variances = [stats[s]["variance"] for s in subjects]
    bars = ax.bar(subjects, variances, color=COLOR_ORANGE)
    ax.bar_label(bars, fmt="%.1f", padding=2)
    ax.set_ylim(0, max(variances) * 1.15 if max(variances) > 0 else 1)
    return fig


def _class_trend_chart(results: dict) -> Figure:
    """Line chart: class average per assessment, plus the trend line."""
    fig, ax = _new_figure()
    _label(ax, "Class Average Across Assessments", "Assessment number",
           "Mean percentage (%)")

    trend = results.get("class_trend", {})
    x = trend.get("assessment_no", [])
    y = trend.get("mean_percentage", [])
    if not x:
        _show_message(ax, "No trend data available")
        return fig

    ax.plot(x, y, marker="o", color=COLOR_MAIN, linewidth=2,
            label="Class average")
    ax.set_xticks(x)  # whole numbers only (assessment 1, 2, 3 ...)

    slope = trend.get("slope")
    if slope is not None and len(x) >= 2:
        # A straight line y = intercept + slope * x passes through the point
        # (mean of x, mean of y), so we can find the intercept from the slope.
        x_arr = np.array(x, dtype=float)
        intercept = float(np.mean(y)) - slope * float(np.mean(x_arr))
        ax.plot(x_arr, intercept + slope * x_arr, linestyle="--",
                color=COLOR_ORANGE,
                label=f"Trend line (slope {slope:+.2f} per assessment)")
    ax.set_ylim(0, 100)
    ax.legend(loc="lower right")
    return fig


def _attendance_vs_marks_chart(df: pd.DataFrame, results: dict) -> Figure:
    """Scatter plot: attendance (x) against marks percentage (y)."""
    fig, ax = _new_figure()
    title = "Attendance vs Marks"
    corr = results.get("correlation", {}).get("overall")
    if corr is not None:
        title += f" (overall correlation r = {corr:.2f})"
    _label(ax, title, "Attendance (%)", "Marks (%)")

    needed = {"attendance_pct", "percentage", "subject"}
    if df.empty or not needed.issubset(df.columns):
        _show_message(ax, "No attendance data available")
        return fig

    data = df.dropna(subset=["attendance_pct", "percentage"])  # NaN ignored
    if data.empty:
        _show_message(ax, "No attendance data available")
        return fig

    for i, (subject, group) in enumerate(data.groupby("subject")):
        ax.scatter(group["attendance_pct"], group["percentage"],
                   color=PALETTE[i % len(PALETTE)], alpha=0.7,
                   edgecolor="white", label=str(subject))
    ax.set_xlim(-2, 102)
    ax.set_ylim(-2, 102)
    ax.legend(title="Subject", loc="lower right")
    return fig


def create_charts(df: pd.DataFrame, results: dict) -> dict[str, Figure]:
    """Build the four dashboard charts.

    Args:
        df: clean DataFrame from load_data (has the `percentage` column).
        results: dict returned by analyze_performance.

    Returns:
        dict with exactly these keys: "subject_means", "subject_variance",
        "class_trend", "attendance_vs_marks".
    """
    return {
        "subject_means": _subject_means_chart(results),
        "subject_variance": _subject_variance_chart(results),
        "class_trend": _class_trend_chart(results),
        "attendance_vs_marks": _attendance_vs_marks_chart(df, results),
    }


# ----------------------------------------------------------------------------
# One student's chart
# ----------------------------------------------------------------------------
def create_student_trend_chart(df: pd.DataFrame, student_id: str) -> Figure:
    """Line chart of one student's percentage across assessments.

    Thin coloured lines show each subject; the thick black dashed line is the
    student's average over all subjects.

    Args:
        df: clean DataFrame from load_data.
        student_id: e.g. "S001".

    Raises:
        ValueError: if the student is not found in df.
    """
    rows = df[df["student_id"].astype(str) == str(student_id)]
    if rows.empty:
        raise ValueError(f"Student '{student_id}' was not found in the data.")

    name = str(rows["student_name"].iloc[0])
    fig, ax = _new_figure()
    _label(ax, f"Progress of {name} ({student_id})", "Assessment number",
           "Percentage (%)")

    # One line per subject.
    by_subject = rows.pivot_table(index="assessment_no", columns="subject",
                                  values="percentage", aggfunc="mean")
    for i, subject in enumerate(by_subject.columns):
        ax.plot(by_subject.index, by_subject[subject], marker="o", linewidth=1.5,
                color=PALETTE[i % len(PALETTE)], label=str(subject))

    # One thick line for the average of all subjects.
    average = rows.groupby("assessment_no")["percentage"].mean()
    ax.plot(average.index, average.values, marker="s", linewidth=3,
            linestyle="--", color="black", label="Average of all subjects")

    ax.set_xticks(list(average.index))
    ax.set_ylim(0, 100)
    ax.legend(loc="lower right")
    return fig


# ----------------------------------------------------------------------------
# Demo data + demo (runs without Streamlit)
# ----------------------------------------------------------------------------
def _demo_dataframe() -> pd.DataFrame:
    """Tiny clean DataFrame matching the SAMPLE results of the agreement."""
    rows = [
        # id, name, subject, assessment_no, marks, max_marks, attendance
        ("S001", "Asha R", "Maths", 1, 72, 100, 88),
        ("S001", "Asha R", "Maths", 2, 76, 100, 88),
        ("S001", "Asha R", "Maths", 3, 80, 100, 86),
        ("S001", "Asha R", "Physics", 1, 65, 100, 90),
        ("S001", "Asha R", "Physics", 2, 70, 100, 88),
        ("S001", "Asha R", "Physics", 3, 74, 100, 87),
        ("S002", "Ravi K", "Maths", 1, 45, 100, 62),
        ("S002", "Ravi K", "Maths", 2, 40, 100, 60),
        ("S002", "Ravi K", "Maths", 3, 35, 100, 58),
        ("S002", "Ravi K", "Physics", 1, 40, 100, 65),
        ("S002", "Ravi K", "Physics", 2, 36, 100, 63),
        ("S002", "Ravi K", "Physics", 3, 32, 100, 61),
    ]
    df = pd.DataFrame(rows, columns=[
        "student_id", "student_name", "subject", "assessment_no",
        "marks", "max_marks", "attendance_pct"])
    df["percentage"] = df["marks"] / df["max_marks"] * 100
    return df


_DEMO_RESULTS = {
    "n_students": 2, "n_subjects": 2, "n_assessments": 3,
    "subject_stats": {
        "Maths": {"mean": 68.5, "variance": 90.3, "std": 9.5, "n": 6},
        "Physics": {"mean": 55.0, "variance": 120.0, "std": 10.95, "n": 6}},
    "correlation": {"overall": 0.71,
                    "by_subject": {"Maths": 0.8, "Physics": 0.6}},
    "class_trend": {"assessment_no": [1, 2, 3],
                    "mean_percentage": [60.0, 62.5, 64.0], "slope": 2.0},
    "student_summary": [],
    "thresholds": {"low_marks_pct": 40, "low_attendance_pct": 75,
                   "negative_slope": -2.0},
}


if __name__ == "__main__":
    # Demo: draw every chart and save it as a PNG (no Streamlit needed).
    out_dir = Path("charts_demo")
    out_dir.mkdir(exist_ok=True)

    demo_df = _demo_dataframe()
    figures = create_charts(demo_df, _DEMO_RESULTS)
    figures["student_S002"] = create_student_trend_chart(demo_df, "S002")

    for key, figure in figures.items():
        path = out_dir / f"{key}.png"
        figure.savefig(path, dpi=100)
        print(f"Saved {path}")