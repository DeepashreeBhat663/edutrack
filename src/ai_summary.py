"""ai_summary.py - Member 4 (GenAI/API).

Asks an LLM to EXPLAIN the numbers in `results` (it must never calculate or invent statistics).
The API key comes from the .env file (variable LLM_API_KEY) - never print or commit it.
SKELETON: both functions return dummy values. Member 4 replaces the bodies.
"""


def call_llm(prompt: str) -> str:
    """Send a prompt to the LLM and return its text reply.

    This is the ONLY place that knows about the LLM provider (not decided yet).
    It will be filled in later.
    """
    # DUMMY value: an empty JSON object as text
    return "{}"


def generate_ai_summary(results: dict) -> dict:
    """Create a supportive, plain-language summary of the analysis results.

    NEVER raises an error.

    Args:
        results: the dict returned by analyze_performance.

    Returns:
        {"ok": bool, "summary": dict, "warnings": list[str], "error": str | None}
        `summary` always has: overall_summary, key_findings, students_needing_support
        (list of {student_id, reason, suggested_support}), recommendations, caveats.
    """
    # DUMMY value (results is not used yet)
    summary = {
        "overall_summary": "Dummy summary: the class is improving slowly, and one student may need support.",
        "key_findings": [
            "Maths has a higher average than Physics.",
            "Higher attendance goes together with higher marks.",
        ],
        "students_needing_support": [
            {
                "student_id": "S002",
                "reason": "Average below 40%, attendance below 75%, marks trending downward.",
                "suggested_support": "Offer a catch-up session and a friendly check-in about attendance.",
            }
        ],
        "recommendations": ["Run a short revision class for Physics."],
        "caveats": ["This is placeholder text, not real AI output."],
    }
    return {"ok": True, "summary": summary, "warnings": ["Dummy output - LLM not connected yet."], "error": None}


if __name__ == "__main__":
    demo = generate_ai_summary({})
    print(demo["summary"]["overall_summary"])
