"""ai_summary.py - turns analysis results into a plain-English summary.

The LLM only EXPLAINS numbers it is given. It never calculates anything.
"""
from __future__ import annotations

import json
import os
import re
import time

from dotenv import load_dotenv

# Change the model name ONLY here. Check on Google's pricing page which model has a free tier.
MODEL_NAME = "gemini-3.1-flash-lite"

# Keys that every summary must have (from the team agreement).
REQUIRED_KEYS = [
    "overall_summary",
    "key_findings",
    "students_needing_support",
    "recommendations",
    "caveats",
]

# Seconds to wait before the one retry after a rate-limit error.
RETRY_WAIT_SECONDS = 5


def build_fallback_summary(results: dict) -> dict:
    """Build a summary from a template, with NO LLM.

    Used when the AI is unavailable. Follows the same schema as the AI summary.
    """
    # .get(key, default) avoids a crash if a key is missing or results is empty.
    n_students = results.get("n_students", 0)
    n_subjects = results.get("n_subjects", 0)
    n_assessments = results.get("n_assessments", 0)
    subject_stats = results.get("subject_stats") or {}
    student_summary = results.get("student_summary") or []
    corr = (results.get("correlation") or {}).get("overall")
    slope = (results.get("class_trend") or {}).get("slope")

    overall = (
        f"This report covers {n_students} students, {n_subjects} subjects "
        f"and {n_assessments} assessments."
    )

    findings: list[str] = []

    # Best and worst subject by average marks.
    if subject_stats:
        best = max(subject_stats, key=lambda s: subject_stats[s]["mean"])
        worst = min(subject_stats, key=lambda s: subject_stats[s]["mean"])
        findings.append(f"{best} has the highest average ({subject_stats[best]['mean']:.1f}%).")
        if worst != best:
            findings.append(f"{worst} has the lowest average ({subject_stats[worst]['mean']:.1f}%).")

    # Attendance vs marks link.
    if corr is None:
        findings.append("There is not enough attendance data to measure its link with marks.")
    elif corr >= 0.3:
        findings.append(f"Higher attendance tends to go with higher marks (correlation {corr:.2f}).")
    elif corr <= -0.3:
        findings.append(f"Higher attendance tends to go with lower marks (correlation {corr:.2f}).")
    else:
        findings.append(f"The link between attendance and marks is weak (correlation {corr:.2f}).")

    # Class trend over assessments.
    if slope is None:
        findings.append("There are too few assessments to describe a class trend.")
    elif slope > 0:
        findings.append(f"Class marks are rising by about {slope:.1f} points per assessment.")
    elif slope < 0:
        findings.append(f"Class marks are falling by about {abs(slope):.1f} points per assessment.")
    else:
        findings.append("Class marks are staying flat across assessments.")

    # Students flagged by Member 2's analysis. We only copy their reasons.
    support: list[dict] = []
    for s in student_summary:
        if s.get("needs_support"):
            support.append({
                "student_id": s.get("student_id", ""),
                "reason": "; ".join(s.get("reasons") or []) or "Flagged by the analysis.",
                "suggested_support": "Arrange a friendly check-in with the student and offer extra help.",
            })

    return {
        "overall_summary": overall,
        "key_findings": findings,
        "students_needing_support": support,
        "recommendations": [
            "Offer extra help sessions for the lowest-scoring subject.",
            "Check in early with students whose attendance or marks are dropping.",
        ],
        "caveats": [
            "This summary was made from a template, not by an AI.",
            "A link between attendance and marks does not prove one causes the other.",
        ],
    }


def build_prompt(results: dict) -> str:
    """Build the instruction text (prompt) that we send to the LLM.

    The prompt includes the computed numbers and strict rules for the reply.
    """
    # The exact shape we want back. It matches the team agreement.
    schema = """{
  "overall_summary": "string",
  "key_findings": ["string"],
  "students_needing_support": [
    {"student_id": "string", "reason": "string", "suggested_support": "string"}
  ],
  "recommendations": ["string"],
  "caveats": ["string"]
}"""

    rules = (
        "You are a supportive assistant helping a teacher understand student performance.\n"
        "RULES:\n"
        "1. Use ONLY the numbers in the DATA below. Do NOT calculate new statistics "
        "and do NOT invent any numbers, students or subjects.\n"
        "2. Be kind and supportive. Never say a student 'failed'. Use wording like "
        "'needs support'.\n"
        "3. Only list students whose needs_support is true, and use their exact student_id.\n"
        "4. Mention in caveats that correlation does not prove cause.\n"
        "5. Reply with JSON ONLY: no extra text, no explanations, no markdown code fences.\n"
        "6. The JSON must follow exactly this schema:\n"
    )

    # json.dumps turns the Python dict into JSON text the LLM can read.
    data_text = json.dumps(results, indent=2, ensure_ascii=False)

    return rules + schema + "\n\nDATA:\n" + data_text



def call_llm(prompt: str) -> str:
    """Send the prompt to Google Gemini and return the reply text.

    This is the ONLY function with provider-specific code.
    Raises an error if the key is missing or the request fails;
    generate_ai_summary catches it and uses the fallback summary.
    """
    # Read LLM_API_KEY from the .env file into the environment.
    load_dotenv()
    api_key = os.getenv("LLM_API_KEY")
    if not api_key or api_key == "your_key_here":
        raise RuntimeError("LLM_API_KEY is missing. Add it to the .env file.")

    # Imported here so the rest of the file still works if the library is not installed yet.
    from google import genai

    # Enforce the exact JSON structure so Gemini cannot rename required keys.
    summary_schema = {
        "type": "object",
        "properties": {
            "overall_summary": {"type": "string"},
            "key_findings": {"type": "array", "items": {"type": "string"}},
            "students_needing_support": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"},
                        "reason": {"type": "string"},
                        "suggested_support": {"type": "string"},
                    },
                    "required": ["student_id", "reason", "suggested_support"],
                },
            },
            "recommendations": {"type": "array", "items": {"type": "string"}},
            "caveats": {"type": "array", "items": {"type": "string"}},
        },
        "required": REQUIRED_KEYS,
    }

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": summary_schema,
        },
    )
    if not response.text:
        raise RuntimeError("The AI returned an empty reply.")
    return response.text  


def parse_llm_json(text: str) -> dict:
    """Turn the LLM's reply text into a summary dict.

    Strips markdown code fences, parses the JSON and checks the required keys.
    Raises ValueError if the reply is not a valid summary.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("The AI reply was empty.")

    cleaned = text.strip()

    # If the reply starts with a code fence, drop the first and last fence lines.
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()[1:]              # remove the opening fence line
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]                        # remove the closing fence line
        cleaned = "\n".join(lines).strip()

    # json.loads converts JSON text into a Python dict. It fails on bad JSON.
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"The AI reply is not valid JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("The AI reply must be a JSON object.")

    # Every required key must be present.
    missing = [key for key in REQUIRED_KEYS if key not in data]
    if missing:
        raise ValueError(f"The AI reply is missing keys: {', '.join(missing)}")

    # Check the types so app.py can trust the data.
    if not isinstance(data["overall_summary"], str):
        raise ValueError("overall_summary must be text.")
    for key in ["key_findings", "students_needing_support", "recommendations", "caveats"]:
        if not isinstance(data[key], list):
            raise ValueError(f"{key} must be a list.")
    for item in data["students_needing_support"]:
        if not isinstance(item, dict) or not {"student_id", "reason", "suggested_support"} <= set(item):
            raise ValueError("Each student entry needs student_id, reason and suggested_support.")

    return data


# Finds numbers like 68.5, 40 or -4.0 in text. The lookbehind part ignores digits
# that belong to words or IDs, so "S002" is not read as the number 2.
NUMBER_PATTERN = re.compile(r"(?<![A-Za-z\d.])-?\d+(?:\.\d+)?")


def _collect_numbers(value: object, found: list[float]) -> None:
    """Walk through results (dicts and lists) and collect every number in `found`."""
    if isinstance(value, bool):          # True/False count as ints in Python, so skip them
        return
    if isinstance(value, (int, float)):
        found.append(float(value))
    elif isinstance(value, dict):
        for item in value.values():
            _collect_numbers(item, found)
    elif isinstance(value, list):
        for item in value:
            _collect_numbers(item, found)


def _number_matches(text_number: str, allowed: list[float]) -> bool:
    """Return True if a number written in text matches any computed number.

    Rounding is allowed: "69" matches 68.5, and "0.7" matches 0.71.
    The tolerance is half of the last digit written.
    """
    decimals = len(text_number.split(".")[1]) if "." in text_number else 0
    value = abs(float(text_number))                 # "falling by 4" matches slope -4.0
    tolerance = 0.5 * (10 ** -decimals) + 1e-9      # half of the last written digit
    return any(abs(abs(a) - value) <= tolerance for a in allowed)


def validate_summary_against_results(summary: dict, results: dict) -> list[str]:
    """Check a summary against the computed results and return warning messages.

    An empty list means no problems were found.
    """
    warnings: list[str] = []

    # ---- 1. Student IDs ----
    known = {}   # student_id -> needs_support
    for student in results.get("student_summary") or []:
        known[student.get("student_id")] = bool(student.get("needs_support"))

    for entry in summary.get("students_needing_support") or []:
        student_id = entry.get("student_id")
        if student_id not in known:
            warnings.append(f"The summary mentions student '{student_id}', who is not in the results.")
        elif not known[student_id]:
            warnings.append(f"The summary lists '{student_id}' as needing support, but the results say they do not.")

    # ---- 2. Numbers in the text ----
    texts: list[str] = [summary.get("overall_summary") or ""]
    for key in ["key_findings", "recommendations", "caveats"]:
        texts.extend(str(t) for t in summary.get(key) or [])
    for entry in summary.get("students_needing_support") or []:
        texts.append(str(entry.get("reason", "")))
        texts.append(str(entry.get("suggested_support", "")))

    allowed: list[float] = []
    _collect_numbers(results, allowed)

    unmatched: list[str] = []
    for text in texts:
        for number in NUMBER_PATTERN.findall(text):
            if not _number_matches(number, allowed) and number not in unmatched:
                unmatched.append(number)

    if unmatched:
        warnings.append(
            "These numbers in the summary were not found in the results: "
            + ", ".join(unmatched) + ". Please double-check them."
        )

    return warnings


def _is_rate_limit(exc: Exception) -> bool:
    """Return True if the error looks like a rate-limit / quota error (HTTP 429)."""
    text = str(exc).lower()
    return "429" in text or "rate limit" in text or "quota" in text or "resource_exhausted" in text


def _clean_error(exc: Exception) -> str:
    """Make a short, safe error message. The API key is hidden if it appears."""
    message = f"{type(exc).__name__}: {exc}"
    key = os.getenv("LLM_API_KEY")
    if key:
        message = message.replace(key, "***")
    return message[:300]


def _fallback_result(results: dict, error: str) -> dict:
    """Build the 'ok = False' result using the template summary (no LLM)."""
    try:
        summary = build_fallback_summary(results if isinstance(results, dict) else {})
    except Exception:
        # Last safety net: a minimal summary that still follows the schema.
        summary = {
            "overall_summary": "A summary could not be created from the data.",
            "key_findings": [],
            "students_needing_support": [],
            "recommendations": [],
            "caveats": ["This summary was made from a template, not by an AI."],
        }
    return {"ok": False, "summary": summary, "warnings": [], "error": error}


def generate_ai_summary(results: dict) -> dict:
    """Create an AI summary of the results. NEVER raises an error.

    Returns {"ok": bool, "summary": dict, "warnings": list[str], "error": str | None}.
    When ok is False, `summary` is the template fallback built without the LLM.
    """
    try:
        if not isinstance(results, dict) or not results:
            return _fallback_result(results, "No results were given, so no AI summary was made.")

        prompt = build_prompt(results)

        try:
            reply = call_llm(prompt)
        except Exception as exc:
            if not _is_rate_limit(exc):
                raise                      # not a rate limit: handled by the outer except
            time.sleep(RETRY_WAIT_SECONDS) # rate limit: wait, then try ONE more time
            reply = call_llm(prompt)

        summary = parse_llm_json(reply)                              # raises ValueError if invalid
        warnings = validate_summary_against_results(summary, results)
        return {"ok": True, "summary": summary, "warnings": warnings, "error": None}

    except Exception as exc:               # catches everything, so this function never raises
        return _fallback_result(results, _clean_error(exc))


if __name__ == "__main__":
    # Small demo: runs without Streamlit and without any API key.
    demo = {
        "n_students": 2, "n_subjects": 2, "n_assessments": 3,
        "subject_stats": {"Maths": {"mean": 68.5, "variance": 90.3, "std": 9.5, "n": 6},
                          "Physics": {"mean": 55.0, "variance": 120.0, "std": 10.95, "n": 6}},
        "correlation": {"overall": 0.71, "by_subject": {"Maths": 0.8, "Physics": 0.6}},
        "class_trend": {"assessment_no": [1, 2, 3], "mean_percentage": [60.0, 62.5, 64.0], "slope": 2.0},
        "student_summary": [
            {"student_id": "S002", "student_name": "Ravi K", "avg_percentage": 38.0,
             "avg_attendance": 62.0, "trend_slope": -4.0, "needs_support": True,
             "reasons": ["Average below 40%", "Attendance below 75%", "Marks trending downward"]}],
    }
    print(json.dumps(build_fallback_summary(demo), indent=2))   # demo only, not inside a function
    print(json.dumps(build_fallback_summary({}), indent=2))     # empty results must not crash