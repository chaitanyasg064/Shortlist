"""Unit tests. The LLM is monkeypatched, so no network or API key is needed."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from fastapi.testclient import TestClient

import interview
import llm
from app import app

client = TestClient(app)


def test_generate_questions_falls_back_to_mock(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    qs = interview.generate_questions("Python", n=3)
    assert len(qs) == 3 and all("Python" in q or q for q in qs)


def test_generate_questions_parses_model_output(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: "1. A?\n2. B?\n3. C?")
    assert interview.generate_questions("Go", n=3) == ["A?", "B?", "C?"]


def test_generate_questions_passes_role_to_model(monkeypatch):
    seen = {}

    def fake(system, user, temperature=0.4):
        seen["prompt"] = user
        return "1. A?\n2. B?"

    monkeypatch.setattr(llm, "chat", fake)
    interview.generate_questions("Python, SQL", n=2, role="Backend Engineer")
    assert "Backend Engineer role" in seen["prompt"] and "Python, SQL" in seen["prompt"]


def test_job_questions_use_skills_not_title(monkeypatch):
    """Mock questions should read naturally: 'experience with Python', not with the job title."""
    import models
    import screening

    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    job = models.Job(title="Backend Engineer", skills=["Python", "FastAPI"], num_questions=3, difficulty="medium")
    assert "Python, FastAPI" in screening.questions_for_job(job)[0]
    assert "Backend Engineer" not in screening.questions_for_job(job)[0]


def test_generate_questions_clamps_n(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    assert len(interview.generate_questions("x", n=999)) <= 5


def test_evaluate_empty_answer():
    out = interview.evaluate_answer("Q?", "   ")
    assert out["evaluation"] == "No answer provided."


def test_evaluate_parses_json_and_clamps(monkeypatch):
    payload = {
        "correctness": 15, "depth": "7", "originality": -3,
        "ai_generated": True, "ai_reason": "generic phrasing",
        "strengths": ["clear"], "improvements": ["examples"], "summary": "ok",
    }
    monkeypatch.setattr(llm, "chat", lambda *a, **k: "```json\n" + json.dumps(payload) + "\n```")
    s = interview.evaluate_answer("Q?", "A")["structured"]
    assert (s["correctness"], s["depth"], s["originality"]) == (10, 7, 0)
    assert s["ai_generated"] is True and s["mock"] is False


def test_evaluate_bad_json_falls_back(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: "not json at all")
    assert interview.evaluate_answer("Q?", "A")["structured"]["mock"] is True


@pytest.mark.parametrize("score,label", [(9, "Strong hire"), (7, "Hire"), (5.5, "Borderline"), (2, "No hire")])
def test_recommendation(score, label):
    assert interview.hiring_recommendation(score) == label


def test_api_health_and_home():
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/").json()["llm_provider"] == "groq"


def test_api_start_interview(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    r = client.post("/start_interview", json={"skills": "Python", "num_questions": 2})
    assert r.status_code == 200 and len(r.json()["questions"]) == 2


def test_api_rejects_bad_difficulty():
    r = client.post("/start_interview", json={"skills": "Python", "difficulty": "nightmare"})
    assert r.status_code == 422


def test_api_summary():
    r = client.post("/summary", json={"scores": [8, 9]})
    assert r.json() == {"overall": 8.5, "recommendation": "Strong hire"}
