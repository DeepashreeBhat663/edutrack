"""EduTrack - Streamlit app (Member 3).

Run with:   streamlit run app.py

Pipeline (public functions only):
    load_data -> analyze_performance -> create_charts -> generate_ai_summary
If a teammate's module is not ready yet, a small stand-in (stub) is used and a
yellow warning at the top of the page tells you which one.
"""

from __future__ import annotations

import io

import pandas as pd
import streamlit as st

from src.charts import create_charts, create_student_trend_chart

SAMPLE_PATH = "data/sample_students.csv"

# ----------------------------------------------------------------------------
# Stand-ins for modules that are not finished yet.
# ----------------------------------------------------------------------------
STUBS_USED: list[str] = []

SAMPLE_RESULTS: dict = {
    "n_students": 2, "n_subjects": 2, "n_assessments": 3,
    "subject_stats": {
        "Maths": {"mean": 68.5, "variance": 90.3, "std": 9.5, "n": 6},
        "Physics": {"mean": 55.0, "variance": 120.0, "std": 10.95, "n": 6}},
    "correlation": {"overall": 0.71,
                    "by_subject": {"Maths": 0.8, "Physics": 0.6}},
    "class_trend": {"assessment_no": [1, 2, 3],
                    "mean_percentage": [60.0, 62.5, 64.0], "slope": 2.0},
    "student_summary": [
        {"student_id": "S001", "student_name": "Asha R",
         "avg_percentage": 74.0, "avg_attendance": 88.0, "trend_slope": 3.0,
         "needs_support": False, "reasons": []},
        {"student_id": "S002", "student_name": "Ravi K",
         "avg_percentage": 38.0, "avg_attendance": 62.0, "trend_slope": -4.0,
         "needs_support": True,
         "reasons": ["Average below 40%", "Attendance below 75%",
                     "Marks trending downward"]}],
    "thresholds": {"low_marks_pct": 40, "low_attendance_pct": 75,
                   "negative_slope": -2.0},
}


def _tiny_dataframe() -> pd.DataFrame:
    """A 12-row clean DataFrame that matches SAMPLE_RESULTS."""
    rows = [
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
    return pd.DataFrame(rows, columns=[
        "student_id", "student_name", "subject", "assessment_no",
        "marks", "max_marks", "attendance_pct"])


def _stub_load_data(file) -> tuple[pd.DataFrame, dict]:
    """Stand-in for src.data_loader.load_data (no real cleaning!)."""
    try:
        df = pd.read_csv(file)
    except FileNotFoundError:
        df = _tiny_dataframe()
    df["percentage"] = df["marks"] / df["max_marks"] * 100
    report = {"rows_read": len(df), "rows_kept": len(df), "rows_dropped": 0,
              "issues": ["Stand-in loader used: no real cleaning was done."]}
    return df, report


def _stub_analyze_performance(df: pd.DataFrame) -> dict:
    """Stand-in for src.analysis.analyze_performance (fixed sample numbers)."""
    return SAMPLE_RESULTS


def _stub_generate_ai_summary(results: dict) -> dict:
    """Stand-in for src.ai_summary.generate_ai_summary."""
    return {
        "ok": False,
        "summary": {
            "overall_summary": "Placeholder summary (AI module not ready).",
            "key_findings": ["Maths average is higher than Physics."],
            "students_needing_support": [
                {"student_id": "S002", "reason": "Low marks and attendance",
                 "suggested_support": "Extra mentoring sessions"}],
            "recommendations": ["Follow up with students flagged above."],
            "caveats": ["This is stand-in text, not a real AI summary."]},
        "warnings": [],
        "error": "AI module is not connected yet (using placeholder).",
    }


try:
    from src.data_loader import load_data
except ImportError:
    load_data = _stub_load_data
    STUBS_USED.append("data_loader")

try:
    from src.analysis import analyze_performance
except ImportError:
    analyze_performance = _stub_analyze_performance
    STUBS_USED.append("analysis")

try:
    from src.ai_summary import generate_ai_summary
except ImportError:
    generate_ai_summary = _stub_generate_ai_summary
    STUBS_USED.append("ai_summary")


# ----------------------------------------------------------------------------
# Cached pipeline steps (st.cache_data = remember results, don't recompute
# every time the user clicks something on the page).
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading and analysing data...")
def load_and_analyze(source: bytes | str) -> tuple[pd.DataFrame, dict, dict]:
    """Run load_data and analyze_performance.

    Args:
        source: bytes of an uploaded file, or a path string for sample data.
    """
    file = io.BytesIO(source) if isinstance(source, bytes) else source
    df, report = load_data(file)
    results = analyze_performance(df)
    return df, report, results


@st.cache_data(show_spinner="Writing the AI summary...")
def get_ai_summary(results: dict) -> dict:
    """Run generate_ai_summary once per set of results (saves API calls)."""
    return generate_ai_summary(results)


# ----------------------------------------------------------------------------
# Display helpers
# ----------------------------------------------------------------------------
def show_cleaning_report(report: dict) -> None:
    """Show the data-quality report."""
    st.header("1. Data quality report")
    col1, col2, col3 = st.columns(3)
    col1.metric("Rows read", report["rows_read"])
    col2.metric("Rows kept", report["rows_kept"])
    col3.metric("Rows dropped", report["rows_dropped"])
    if report["issues"]:
        with st.expander("What was found or removed?", expanded=True):
            for issue in report["issues"]:
                st.write(f"- {issue}")
    else:
        st.success("No data problems found.")


def show_subject_table(results: dict) -> None:
    """Show the subject statistics table."""
    st.header("2. Subject statistics")
    table = pd.DataFrame(results["subject_stats"]).T
    table = table.rename(columns={"mean": "Mean (%)", "variance": "Variance",
                                  "std": "Std dev", "n": "Marks counted"})
    table.index.name = "Subject"
    st.dataframe(table.round(2), use_container_width=True)


def show_charts(figures: dict) -> None:
    """Show the four charts in a 2 x 2 grid."""
    st.header("3. Charts")
    left, right = st.columns(2)
    with left:
        st.pyplot(figures["subject_means"])
        st.pyplot(figures["class_trend"])
    with right:
        st.pyplot(figures["subject_variance"])
        st.pyplot(figures["attendance_vs_marks"])


def show_support_table(results: dict) -> None:
    """Show the students who may benefit from support, with reasons."""
    st.header("4. Students who may benefit from support")
    flagged = [s for s in results["student_summary"] if s["needs_support"]]
    if not flagged:
        st.success("No students were flagged. Great!")
        return
    table = pd.DataFrame({
        "Student ID": [s["student_id"] for s in flagged],
        "Name": [s["student_name"] for s in flagged],
        "Average (%)": [s["avg_percentage"] for s in flagged],
        "Attendance (%)": [s["avg_attendance"] for s in flagged],
        "Reasons": ["; ".join(s["reasons"]) for s in flagged],
    })
    st.dataframe(table, hide_index=True, use_container_width=True)


def show_student_chart(df: pd.DataFrame, results: dict) -> None:
    """Let the user pick a student and show that student's trend chart."""
    st.header("5. Individual student trend")
    students = results["student_summary"]
    if not students:
        st.info("No students to show.")
        return
    names = {s["student_id"]: s["student_name"] for s in students}
    chosen = st.selectbox("Choose a student", list(names.keys()),
                          format_func=lambda sid: f"{sid} - {names[sid]}")
    st.pyplot(create_student_trend_chart(df, chosen))


def show_ai_summary(ai: dict) -> None:
    """Show the AI summary; on failure show the error AND the fallback."""
    st.header("6. AI summary")
    if not ai["ok"]:
        st.error(ai["error"] or "The AI summary could not be generated.")
    for warning in ai["warnings"]:
        st.warning(warning)

    summary = ai["summary"]  # always follows the agreed schema
    st.subheader("Overall")
    st.write(summary["overall_summary"])

    st.subheader("Key findings")
    for item in summary["key_findings"]:
        st.write(f"- {item}")

    st.subheader("Students who may benefit from support")
    for s in summary["students_needing_support"]:
        st.write(f"- **{s['student_id']}**: {s['reason']} "
                 f"(suggested support: {s['suggested_support']})")

    st.subheader("Recommendations")
    for item in summary["recommendations"]:
        st.write(f"- {item}")

    st.subheader("Caveats")
    for item in summary["caveats"]:
        st.write(f"- {item}")


# ----------------------------------------------------------------------------
# The page
# ----------------------------------------------------------------------------
def main() -> None:
    """Build the whole Streamlit page."""
    st.set_page_config(page_title="EduTrack", layout="wide")
    st.title("EduTrack - Student Performance Analytics")
    st.caption("Upload a marks CSV to see subject statistics, trends and "
               "students who may benefit from extra support.")

    if STUBS_USED:
        st.warning("Using stand-in code for: " + ", ".join(STUBS_USED)
                   + ". Numbers shown for those parts are not real yet.")

    # --- Choose the data source ---
    uploaded = st.file_uploader("Upload a CSV file", type=["csv"])
    if st.button("Use sample data"):
        st.session_state["use_sample"] = True  # remembered between clicks

    if uploaded is not None:
        source: bytes | str = uploaded.getvalue()
    elif st.session_state.get("use_sample"):
        source = SAMPLE_PATH
    else:
        st.info("Upload a CSV file or click 'Use sample data' to begin.")
        st.stop()

    # --- Run the pipeline; show friendly errors ---
    try:
        df, report, results = load_and_analyze(source)
        figures = create_charts(df, results)
        ai = get_ai_summary(results)

        show_cleaning_report(report)
        show_subject_table(results)
        show_charts(figures)
        show_support_table(results)
        show_student_chart(df, results)
        show_ai_summary(ai)
    except ValueError as err:
        st.error(str(err))


main()
