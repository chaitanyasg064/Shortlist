"""Interview logic: question generation and structured answer evaluation."""
import json
import logging
import re
from dataclasses import dataclass, asdict

import llm

log = logging.getLogger(__name__)

DIFFICULTIES = ("easy", "medium", "hard")
SCORE_KEYS = ("correctness", "depth", "originality")


# ---------------------------------------------------------------- questions
def _mock_questions(skills: str, n: int, difficulty: str) -> list[str]:
    pool = [
        f"Walk me through your experience with {skills}.",
        f"Describe a challenging problem you solved using {skills}.",
        f"What is a common mistake people make with {skills}, and how do you avoid it?",
        f"How would you test and debug a production issue involving {skills}?",
        f"How would you design a scalable system around {skills}?",
    ]
    return pool[:n]


def _parse_numbered(text: str) -> list[str]:
    items = re.findall(r"^\s*\d+[\.\)]\s*(.+)$", text, re.MULTILINE)
    return [i.strip() for i in items if i.strip()]


def generate_questions(
    skills: str, n: int = 3, difficulty: str = "medium", role: str | None = None
) -> list[str]:
    """Return `n` interview questions as a list of plain strings.

    `role` (optional) is the job title, used to give the model context.
    """
    skills = (skills or "").strip() or "general software engineering"
    n = max(1, min(int(n), 10))
    difficulty = difficulty if difficulty in DIFFICULTIES else "medium"

    system = "You are a senior technical interviewer. Be concise and practical."
    role_part = f" for a {role.strip()} role" if role and role.strip() else ""
    user = (
        f"Generate exactly {n} {difficulty}-level interview questions{role_part} to assess a "
        f"candidate's skills in: {skills}. Mix conceptual and scenario-based questions. "
        "Return ONLY a numbered list (1. ... 2. ...), no preamble."
    )
    text = llm.chat(system, user, temperature=0.7)
    parsed = _parse_numbered(text) if text else []
    if len(parsed) >= n:
        return parsed[:n]
    return _mock_questions(skills, n, difficulty)


# --------------------------------------------------------------- evaluation
@dataclass
class Evaluation:
    correctness: int
    depth: int
    originality: int
    overall: float
    ai_generated: bool
    ai_reason: str
    strengths: list[str]
    improvements: list[str]
    summary: str
    mock: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def _clamp(v) -> int:
    try:
        return max(0, min(10, int(round(float(v)))))
    except (TypeError, ValueError):
        return 0


def _mock_evaluation() -> Evaluation:
    return Evaluation(
        correctness=7, depth=6, originality=5, overall=6.0,
        ai_generated=False, ai_reason="Mock mode: no live model available.",
        strengths=["Clear structure"], improvements=["Add concrete examples"],
        summary="Mock evaluation - GROQ_API_KEY not configured or Groq unavailable.",
        mock=True,
    )


def _extract_json(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def evaluate_answer(question: str, answer: str) -> dict:
    """Score an answer and return a structured evaluation dict."""
    if not answer or not answer.strip():
        return {"evaluation": "No answer provided.", "structured": None}

    system = (
        "You are a strict but fair technical interview grader. "
        "Reply with a single JSON object and nothing else."
    )
    user = (
        f"Question: {question}\nAnswer: {answer}\n\n"
        "Return JSON with keys: correctness (0-10 int), depth (0-10 int), "
        "originality (0-10 int), ai_generated (bool), ai_reason (short string), "
        "strengths (list of short strings), improvements (list of short strings), "
        "summary (one sentence)."
    )
    text = llm.chat(system, user, temperature=0.2)
    data = _extract_json(text) if text else None

    if not data:
        ev = _mock_evaluation()
    else:
        c, d, o = (_clamp(data.get(k)) for k in SCORE_KEYS)
        ev = Evaluation(
            correctness=c, depth=d, originality=o,
            overall=round((c + d + o) / 3, 1),
            ai_generated=bool(data.get("ai_generated", False)),
            ai_reason=str(data.get("ai_reason", ""))[:300],
            strengths=[str(s) for s in data.get("strengths", [])][:5],
            improvements=[str(s) for s in data.get("improvements", [])][:5],
            summary=str(data.get("summary", ""))[:400],
        )

    d = ev.to_dict()
    return {"evaluation": format_evaluation(ev), "structured": d}


def format_evaluation(ev: Evaluation) -> str:
    """Human-readable text form, kept for backwards compatibility."""
    return (
        f"Correctness: {ev.correctness}/10\n"
        f"Depth: {ev.depth}/10\n"
        f"Originality: {ev.originality}/10\n"
        f"Overall: {ev.overall}/10\n"
        f"AI Generated: {'Yes' if ev.ai_generated else 'No'} - {ev.ai_reason}\n"
        f"Summary: {ev.summary}"
    )


def hiring_recommendation(overall: float) -> str:
    """Map an average score to a hiring recommendation."""
    if overall >= 8:
        return "Strong hire"
    if overall >= 6.5:
        return "Hire"
    if overall >= 5:
        return "Borderline"
    return "No hire"
