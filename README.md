# EduTrack - AI-Powered Student Performance Analytics

EduTrack reads a CSV of student marks and attendance, cleans it, calculates statistics
(averages, variance, trends, attendance correlation), draws charts, and uses a GenAI model
to explain the numbers in plain, supportive language. It also flags students who may
"need support". Built by a team of 4 in a one-day college workshop.

## Setup

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment:
   ```
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   ```
3. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and put your LLM API key in it (never commit `.env`):
   ```
   LLM_API_KEY=your_key_here
   ```

## How to run

```
streamlit run app.py
```

Each module also has a small demo that runs without Streamlit, for example:

```
python -m src.analysis
```

## Who writes what

| Member | Role | Files |
|--------|------|-------|
| 1 | Data | `src/data_loader.py`, `src/data_generator.py`, `data/sample_students.csv` |
| 2 | Maths | `src/analysis.py` |
| 3 | Charts / App | `src/charts.py`, `app.py` |
| 4 | GenAI / API | `src/ai_summary.py` |

Everyone also writes `tests/test_<their module>.py`.
Function names, inputs, outputs and data formats are fixed by the team agreement.
