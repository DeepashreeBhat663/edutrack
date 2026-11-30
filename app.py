"""app.py - Member 3 (Charts/App).

Streamlit app. Run with:  streamlit run app.py
Calls the public functions in order: load_data -> analyze_performance -> create_charts -> generate_ai_summary
"""
import streamlit as st

from src.ai_summary import generate_ai_summary
from src.analysis import analyze_performance
from src.charts import create_charts, create_student_trend_chart
from src.data_loader import load_data

st.set_page_config(page_title="EduTrack", layout="wide")
st.title("EduTrack - Student Performance Analytics")

# Use an uploaded CSV if there is one, otherwise the sample file
uploaded = st.file_uploader("Upload a student CSV (optional)", type="csv")
source = uploaded if uploaded is not None else "data/sample_students.csv"

# Step 1: load and clean the data
try:
    df, report = load_data(source)
except ValueError as err:  # load_data gives a human-readable message
    st.error(str(err))
    st.stop()

# Steps 2-4: analyse, draw charts, ask the AI to explain
results = analyze_performance(df)
charts = create_charts(df, results)
ai = generate_ai_summary(results)

# Display everything
st.subheader("Data cleaning report")
st.json(report)
st.dataframe(df)

st.subheader("Analysis results")
st.json(results)

st.subheader("Charts")
col1, col2 = st.columns(2)
chart_names = list(charts.keys())
for i, name in enumerate(chart_names):
    with (col1 if i % 2 == 0 else col2):
        st.pyplot(charts[name])

st.subheader("Individual student trend")
student_id = st.selectbox("Choose a student", sorted(df["student_id"].unique()))
st.pyplot(create_student_trend_chart(df, student_id))

st.subheader("AI summary")
for warning in ai["warnings"]:
    st.warning(warning)
if ai["error"]:
    st.error(ai["error"])
st.json(ai["summary"])
