"""API tests for auth, profiles, jobs + AI screening and connections.

Uses a throwaway SQLite file and a stubbed LLM, so no network or key is needed.
"""
import json

import pytest
from fastapi.testclient import TestClient

import llm
from app import app


@pytest.fixture(autouse=True)
def stub_llm(monkeypatch):
    """Deterministic model: numbered questions, and a JSON evaluation."""

    def fake_chat(system, user, temperature=0.4):
        if "numbered list" in user:
            return "1. Explain indexing?\n2. What is a race condition?\n3. Describe CAP theorem?"
        return json.dumps({
            "correctness": 8, "depth": 7, "originality": 6, "ai_generated": True,
            "ai_reason": "generic phrasing", "strengths": ["clear"], "improvements": ["examples"],
            "summary": "solid answer",
        })

    monkeypatch.setattr(llm, "chat", fake_chat)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


_counter = {"n": 0}


def make_user(client, role="candidate", name="Test User"):
    _counter["n"] += 1
    email = f"user{_counter['n']}@example.com"
    r = client.post("/api/auth/signup", json={"name": name, "email": email, "password": "password123", "role": role})
    assert r.status_code == 201, r.text
    body = r.json()
    return {"id": body["user"]["id"], "email": email, "h": {"Authorization": f"Bearer {body['token']}"}}


# ------------------------------------------------------------------- auth
def test_signup_login_me(client):
    u = make_user(client, name="Asha")
    login = client.post("/api/auth/login", json={"email": u["email"], "password": "password123"})
    assert login.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {login.json()['token']}"})
    assert me.json()["name"] == "Asha"


def test_duplicate_email_and_bad_password(client):
    u = make_user(client)
    dup = client.post("/api/auth/signup", json={"name": "X", "email": u["email"], "password": "password123"})
    assert dup.status_code == 409
    bad = client.post("/api/auth/login", json={"email": u["email"], "password": "wrong-password"})
    assert bad.status_code == 401


def test_validation_and_unauthenticated(client):
    short = client.post("/api/auth/signup", json={"name": "X", "email": "a@b.co", "password": "short"})
    assert short.status_code == 422
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/jobs", headers={"Authorization": "Bearer garbage"}).status_code == 401


# --------------------------------------------------------------- profiles
def test_profile_update_and_sections(client):
    u = make_user(client)
    r = client.put("/api/users/me", headers=u["h"], json={
        "headline": "Backend dev", "about": "Hi", "location": "Pune", "skills": ["Python", " python ", "SQL", ""],
    })
    assert r.json()["skills"] == ["Python", "SQL"]  # de-duplicated and trimmed

    exp = client.post("/api/users/me/experience", headers=u["h"],
                      json={"title": "Engineer", "company": "Acme", "start": "2022"})
    assert exp.status_code == 201 and len(exp.json()["experiences"]) == 1
    edu = client.post("/api/users/me/education", headers=u["h"], json={"school": "VTU", "year": "2022"})
    assert len(edu.json()["educations"]) == 1

    exp_id = exp.json()["experiences"][0]["id"]
    after = client.delete(f"/api/users/me/experience/{exp_id}", headers=u["h"])
    assert after.json()["experiences"] == []


def test_cannot_delete_someone_elses_experience(client):
    a, b = make_user(client), make_user(client)
    exp = client.post("/api/users/me/experience", headers=a["h"], json={"title": "T", "company": "C"})
    exp_id = exp.json()["experiences"][0]["id"]
    assert client.delete(f"/api/users/me/experience/{exp_id}", headers=b["h"]).status_code == 404


def test_view_profile_and_search(client):
    a, b = make_user(client, name="Zed Findable"), make_user(client)
    client.put("/api/users/me", headers=a["h"], json={"headline": "Rustacean", "skills": ["Rust"]})
    assert client.get(f"/api/users/{a['id']}", headers=b["h"]).json()["headline"] == "Rustacean"
    assert client.get("/api/users/999999", headers=b["h"]).status_code == 404
    found = client.get("/api/users", params={"q": "rust"}, headers=b["h"]).json()
    assert any(p["id"] == a["id"] for p in found)
    assert all(p["id"] != b["id"] for p in found)  # never lists yourself


# ------------------------------------------------------------ jobs + AI
JOB = {"title": "Backend Engineer", "company": "Acme", "location": "Remote",
       "description": "Build APIs", "skills": ["Python"], "num_questions": 3, "difficulty": "medium"}


def test_only_recruiters_post_jobs(client):
    cand, rec = make_user(client), make_user(client, "recruiter")
    assert client.post("/api/jobs", headers=cand["h"], json=JOB).status_code == 403
    assert client.post("/api/jobs", headers=rec["h"], json=JOB).status_code == 201


def test_full_screening_flow(client):
    rec, cand = make_user(client, "recruiter"), make_user(client)
    job = client.post("/api/jobs", headers=rec["h"], json=JOB).json()

    listed = client.get("/api/jobs", headers=cand["h"]).json()
    assert any(j["id"] == job["id"] and j["my_application"] is None for j in listed)

    app1 = client.post(f"/api/jobs/{job['id']}/apply", headers=cand["h"]).json()
    assert app1["status"] == "applied" and len(app1["questions"]) == 3
    # Applying again resumes the same application instead of creating a second one.
    assert client.post(f"/api/jobs/{job['id']}/apply", headers=cand["h"]).json()["id"] == app1["id"]

    wrong = client.post(f"/api/applications/{app1['id']}/submit", headers=cand["h"], json={"answers": ["only one"]})
    assert wrong.status_code == 422

    done = client.post(f"/api/applications/{app1['id']}/submit", headers=cand["h"],
                       json={"answers": ["a", "b", "c"]}).json()
    assert done["status"] == "screened" and done["overall"] == 7.0 and done["recommendation"] == "Hire"
    # The AI-detection verdict is hidden from the candidate...
    assert "ai_generated" not in done["evaluations"][0]
    again = client.post(f"/api/applications/{app1['id']}/submit", headers=cand["h"], json={"answers": ["a", "b", "c"]})
    assert again.status_code == 409

    # ...but the recruiter sees it, plus the ranked applicant list.
    full = client.get(f"/api/applications/{app1['id']}", headers=rec["h"]).json()
    assert full["evaluations"][0]["ai_generated"] is True
    board = client.get(f"/api/jobs/{job['id']}/applications", headers=rec["h"]).json()
    assert board["applications"][0]["candidate"]["id"] == cand["id"]


def test_blank_answer_scores_zero_not_crash(client):
    rec, cand = make_user(client, "recruiter"), make_user(client)
    job = client.post("/api/jobs", headers=rec["h"], json=JOB).json()
    application = client.post(f"/api/jobs/{job['id']}/apply", headers=cand["h"]).json()
    done = client.post(f"/api/applications/{application['id']}/submit", headers=cand["h"],
                       json={"answers": ["real answer", "  ", ""]}).json()
    assert [e["overall"] for e in done["evaluations"]][1:] == [0.0, 0.0]


def test_job_permissions(client):
    rec, other, cand, nosy = (make_user(client, "recruiter"), make_user(client, "recruiter"),
                              make_user(client), make_user(client))
    job = client.post("/api/jobs", headers=rec["h"], json=JOB).json()
    application = client.post(f"/api/jobs/{job['id']}/apply", headers=cand["h"]).json()

    assert client.get(f"/api/jobs/{job['id']}/applications", headers=other["h"]).status_code == 403
    assert client.patch(f"/api/jobs/{job['id']}", headers=other["h"], json={"is_open": False}).status_code == 403
    assert client.get(f"/api/applications/{application['id']}", headers=nosy["h"]).status_code == 404
    assert client.post(f"/api/applications/{application['id']}/submit", headers=nosy["h"],
                       json={"answers": ["a", "b", "c"]}).status_code == 404
    assert client.post(f"/api/jobs/{job['id']}/apply", headers=rec["h"]).status_code == 403  # recruiters can't apply


def test_closed_job_rejects_new_applications(client):
    rec, cand = make_user(client, "recruiter"), make_user(client)
    job = client.post("/api/jobs", headers=rec["h"], json=JOB).json()
    assert client.patch(f"/api/jobs/{job['id']}", headers=rec["h"], json={"is_open": False}).json()["is_open"] is False
    assert client.post(f"/api/jobs/{job['id']}/apply", headers=cand["h"]).status_code == 409
    assert all(j["id"] != job["id"] for j in client.get("/api/jobs", headers=cand["h"]).json())
    mine = client.get("/api/jobs", params={"mine": "true"}, headers=rec["h"]).json()
    assert any(j["id"] == job["id"] for j in mine)


def test_my_applications(client):
    rec, cand = make_user(client, "recruiter"), make_user(client)
    job = client.post("/api/jobs", headers=rec["h"], json=JOB).json()
    client.post(f"/api/jobs/{job['id']}/apply", headers=cand["h"])
    mine = client.get("/api/applications/mine", headers=cand["h"]).json()
    assert mine[0]["job"]["id"] == job["id"]


# ------------------------------------------------------------ connections
def test_connection_lifecycle(client):
    a, b = make_user(client), make_user(client)
    assert client.post(f"/api/connections/{b['id']}", headers=a["h"]).json()["status"] == "pending"
    assert client.post(f"/api/connections/{b['id']}", headers=a["h"]).status_code == 409  # duplicate
    assert client.get(f"/api/users/{b['id']}", headers=a["h"]).json()["connection"]["state"] == "pending_sent"
    assert client.get(f"/api/users/{a['id']}", headers=b["h"]).json()["connection"]["state"] == "pending_received"

    incoming = client.get("/api/connections/requests", headers=b["h"]).json()["incoming"]
    assert incoming[0]["user"]["id"] == a["id"]

    # The sender cannot accept their own request.
    assert client.post(f"/api/connections/requests/{incoming[0]['id']}/accept", headers=a["h"]).status_code == 404
    assert client.post(f"/api/connections/requests/{incoming[0]['id']}/accept", headers=b["h"]).status_code == 200

    assert [p["id"] for p in client.get("/api/connections", headers=a["h"]).json()] == [b["id"]]
    assert [p["id"] for p in client.get("/api/connections", headers=b["h"]).json()] == [a["id"]]
    assert client.delete(f"/api/connections/{b['id']}", headers=a["h"]).json()["state"] == "none"
    assert client.get("/api/connections", headers=a["h"]).json() == []


def test_decline_and_crossed_requests(client):
    a, b, c = make_user(client), make_user(client), make_user(client)
    client.post(f"/api/connections/{b['id']}", headers=a["h"])
    request_id = client.get("/api/connections/requests", headers=b["h"]).json()["incoming"][0]["id"]
    assert client.post(f"/api/connections/requests/{request_id}/decline", headers=b["h"]).status_code == 200
    assert client.get("/api/connections/requests", headers=b["h"]).json()["incoming"] == []

    # If both people ask each other, the second request completes the connection.
    client.post(f"/api/connections/{c['id']}", headers=a["h"])
    assert client.post(f"/api/connections/{a['id']}", headers=c["h"]).json()["status"] == "accepted"


def test_cannot_connect_with_self_or_nobody(client):
    a = make_user(client)
    assert client.post(f"/api/connections/{a['id']}", headers=a["h"]).status_code == 400
    assert client.post("/api/connections/999999", headers=a["h"]).status_code == 404
