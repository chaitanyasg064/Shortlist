"""AI screening for job applications, built on the interview engine."""
from concurrent.futures import ThreadPoolExecutor

import interview
import models


def questions_for_job(job: models.Job) -> list[str]:
    topic = ", ".join(job.skills) if job.skills else job.title
    return interview.generate_questions(topic, n=job.num_questions, difficulty=job.difficulty, role=job.title)


def _evaluate_one(pair: tuple[str, str]) -> dict:
    question, answer = pair
    result = interview.evaluate_answer(question, answer)
    structured = result.get("structured")
    if structured:
        return structured
    # Blank answers are scored zero instead of being sent to the model.
    return {
        "correctness": 0, "depth": 0, "originality": 0, "overall": 0.0,
        "ai_generated": False, "ai_reason": "",
        "strengths": [], "improvements": ["No answer provided."],
        "summary": "No answer provided.", "mock": False,
    }


def score_answers(questions: list[str], answers: list[str]) -> tuple[list[dict], float, str]:
    """Evaluate every answer in parallel; return (evaluations, overall, recommendation)."""
    with ThreadPoolExecutor(max_workers=min(5, len(questions))) as pool:
        evaluations = list(pool.map(_evaluate_one, zip(questions, answers)))
    overall = round(sum(e["overall"] for e in evaluations) / len(evaluations), 1)
    return evaluations, overall, interview.hiring_recommendation(overall)
