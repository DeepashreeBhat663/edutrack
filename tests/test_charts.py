"""Tests for src/charts.py (Member 3).

Run from the project root (the folder that contains app.py):
    python -m tests.test_charts        (plain Python, no extra install)
    python -m pytest tests/test_charts.py   (if pytest is installed)
"""

from __future__ import annotations

import pandas as pd
from matplotlib.figure import Figure

# _demo_dataframe / _DEMO_RESULTS are small sample inputs kept in charts.py.
from src.charts import (
    _DEMO_RESULTS,
    _demo_dataframe,
    create_charts,
    create_student_trend_chart,
)

EXPECTED_KEYS = {"subject_means", "subject_variance", "class_trend",
                 "attendance_vs_marks"}


def _has_title_and_labels(fig: Figure) -> bool:
    """True if the first drawing area has a title and both axis labels."""
    ax = fig.axes[0]
    return bool(ax.get_title() and ax.get_xlabel() and ax.get_ylabel())


def test_create_charts_returns_exact_keys() -> None:
    figures = create_charts(_demo_dataframe(), _DEMO_RESULTS)
    assert set(figures.keys()) == EXPECTED_KEYS


def test_every_chart_is_a_figure_with_title_and_labels() -> None:
    figures = create_charts(_demo_dataframe(), _DEMO_RESULTS)
    for key, fig in figures.items():
        assert isinstance(fig, Figure), key
        assert _has_title_and_labels(fig), key


def test_charts_survive_empty_data() -> None:
    """Empty inputs must not crash; we still get 4 labelled figures."""
    empty_df = pd.DataFrame(columns=_demo_dataframe().columns)
    empty_results = {"subject_stats": {}, "correlation": {},
                     "class_trend": {}, "thresholds": {}}
    figures = create_charts(empty_df, empty_results)
    assert set(figures.keys()) == EXPECTED_KEYS
    for key, fig in figures.items():
        assert _has_title_and_labels(fig), key


def test_charts_ignore_missing_attendance() -> None:
    """A NaN attendance must be skipped, not crash the scatter plot."""
    df = _demo_dataframe()
    df.loc[0, "attendance_pct"] = float("nan")
    figures = create_charts(df, _DEMO_RESULTS)
    assert isinstance(figures["attendance_vs_marks"], Figure)


def test_student_trend_chart_works() -> None:
    fig = create_student_trend_chart(_demo_dataframe(), "S001")
    assert isinstance(fig, Figure)
    assert "Asha R" in fig.axes[0].get_title()
    assert _has_title_and_labels(fig)


def test_student_trend_chart_unknown_student_raises() -> None:
    try:
        create_student_trend_chart(_demo_dataframe(), "S999")
    except ValueError as err:
        assert "S999" in str(err)
    else:
        raise AssertionError("Expected ValueError for an unknown student")


if __name__ == "__main__":
    # Tiny runner so the tests work without pytest.
    tests = [(name, fn) for name, fn in sorted(globals().items())
             if name.startswith("test_") and callable(fn)]
    for name, fn in tests:
        fn()
        print(f"PASS  {name}")
    print(f"\nAll {len(tests)} tests passed.")