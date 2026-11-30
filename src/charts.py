"""charts.py - Member 3 (Charts/App).

Builds matplotlib figures. Never call plt.show(); return the Figure objects instead.
SKELETON: both functions draw dummy charts. Member 3 replaces them with real charts.
"""
import pandas as pd
from matplotlib.figure import Figure


def create_charts(df: pd.DataFrame, results: dict) -> dict[str, Figure]:
    """Create the four dashboard charts.

    Args:
        df: the clean DataFrame from load_data.
        results: the dict returned by analyze_performance.

    Returns:
        A dict with exactly these keys: "subject_means", "subject_variance",
        "class_trend", "attendance_vs_marks". Each value is a matplotlib Figure.
    """
    charts: dict[str, Figure] = {}

    # 1) Bar chart of average % per subject (dummy numbers)
    fig = Figure(figsize=(6, 4))  # Figure() (not plt.figure) avoids global state
    ax = fig.add_subplot(111)
    ax.bar(["Maths", "Physics"], [68.5, 55.0], color=["#4C78A8", "#F58518"])
    ax.set_title("Average Percentage by Subject")
    ax.set_xlabel("Subject")
    ax.set_ylabel("Average percentage (%)")
    charts["subject_means"] = fig

    # 2) Bar chart of variance per subject (dummy numbers)
    fig = Figure(figsize=(6, 4))
    ax = fig.add_subplot(111)
    ax.bar(["Maths", "Physics"], [90.3, 120.0], color=["#4C78A8", "#F58518"])
    ax.set_title("Score Variance by Subject")
    ax.set_xlabel("Subject")
    ax.set_ylabel("Sample variance")
    charts["subject_variance"] = fig

    # 3) Line chart of class average per assessment (dummy numbers)
    fig = Figure(figsize=(6, 4))
    ax = fig.add_subplot(111)
    ax.plot([1, 2, 3], [60.0, 62.5, 64.0], marker="o", color="#4C78A8")
    ax.set_title("Class Average Trend")
    ax.set_xlabel("Assessment number")
    ax.set_ylabel("Average percentage (%)")
    charts["class_trend"] = fig

    # 4) Scatter of attendance vs marks (dummy numbers)
    fig = Figure(figsize=(6, 4))
    ax = fig.add_subplot(111)
    ax.scatter([62, 75, 88, 90], [38, 55, 74, 80], color="#F58518")
    ax.set_title("Attendance vs Marks")
    ax.set_xlabel("Attendance (%)")
    ax.set_ylabel("Marks (%)")
    charts["attendance_vs_marks"] = fig

    return charts


def create_student_trend_chart(df: pd.DataFrame, student_id: str) -> Figure:
    """Create a line chart of one student's percentage across assessments.

    Args:
        df: the clean DataFrame from load_data.
        student_id: the student to plot, e.g. "S001".

    Returns:
        A matplotlib Figure.
    """
    fig = Figure(figsize=(6, 4))
    ax = fig.add_subplot(111)
    ax.plot([1, 2, 3], [70.0, 68.0, 75.0], marker="o", color="#4C78A8")  # dummy numbers
    ax.set_title(f"Performance Trend - {student_id}")
    ax.set_xlabel("Assessment number")
    ax.set_ylabel("Percentage (%)")
    return fig


if __name__ == "__main__":
    demo_figs = create_charts(pd.DataFrame(), {})
    print(list(demo_figs.keys()))
    create_student_trend_chart(pd.DataFrame(), "S001").savefig("demo_student_trend.png")
