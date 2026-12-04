"""Load demo data: python seed.py

Creates fictional people, jobs, screened applications and connections so the
app looks alive in a demo. Safe to run twice (it skips if the data exists).
Every demo account uses the password: password123
"""
from datetime import datetime, timezone

import models
from database import SessionLocal, init_db
from interview import hiring_recommendation
from security import hash_password

PASSWORD = "password123"

QUESTIONS = [
    "How would you find and fix a slow SQL query in production?",
    "Explain how you would design rate limiting for a public REST API.",
    "Describe a race condition you have hit and how you resolved it.",
]


def evaluation(c, d, o, summary, strengths, improvements, ai=False, reason="Specific, first-hand details."):
    return {
        "correctness": c, "depth": d, "originality": o, "overall": round((c + d + o) / 3, 1),
        "ai_generated": ai, "ai_reason": reason,
        "strengths": strengths, "improvements": improvements, "summary": summary, "mock": False,
    }


def main() -> None:
    init_db()
    db = SessionLocal()
    if db.query(models.User).filter_by(email="recruiter@demo.dev").first():
        print("Demo data already loaded. Delete hiring.db to start over.")
        return

    def user(name, email, role, headline, location, skills, about=""):
        u = models.User(name=name, email=email, role=role, headline=headline, location=location,
                        skills=skills, about=about, password_hash=hash_password(PASSWORD))
        db.add(u)
        db.flush()
        return u

    priya = user("Priya Nair", "recruiter@demo.dev", "recruiter", "Engineering recruiter at Northwind Labs",
                 "Bengaluru", ["Technical hiring", "Sourcing"],
                 "I hire engineers for Northwind Labs. I read every application, so be specific.")
    maya = user("Maya Rao", "maya@demo.dev", "candidate", "Backend engineer: Python, FastAPI, PostgreSQL",
                "Pune", ["Python", "FastAPI", "PostgreSQL", "Docker"],
                "Two years building APIs for logistics software. I like small services, good tests and boring deploys.")
    arjun = user("Arjun Mehta", "arjun@demo.dev", "candidate", "Full-stack developer", "Mumbai",
                 ["Python", "React", "SQL"])
    sana = user("Sana Iqbal", "sana@demo.dev", "candidate", "Data and backend engineer", "Hyderabad",
                ["Python", "Airflow", "SQL"])
    dev = user("Dev Kulkarni", "dev@demo.dev", "candidate", "Final-year CS student", "Pune", ["Java", "Python"])
    user("Ishita Verma", "ishita@demo.dev", "candidate", "Frontend engineer", "Delhi", ["React", "TypeScript", "CSS"])

    db.add_all([
        models.Experience(user_id=maya.id, title="Backend Engineer", company="FleetWise", start="2023", end=None,
                          description="Built the dispatch API (FastAPI, PostgreSQL) serving 40k requests a day. "
                                      "Cut p95 latency from 900 ms to 220 ms by fixing N+1 queries."),
        models.Experience(user_id=maya.id, title="Software Intern", company="Kiln Systems", start="2022", end="2023",
                          description="Wrote integration tests and a CSV import tool for the support team."),
        models.Education(user_id=maya.id, school="Pune Institute of Technology", degree="B.E. Computer Engineering",
                         year="2022"),
    ])

    backend = models.Job(
        recruiter_id=priya.id, title="Backend Engineer", company="Northwind Labs", location="Bengaluru",
        description="Own services that move millions of parcels a week. You will design APIs, tune queries "
                    "and be on call for what you build.\n\nWe care about tests, clear writing and calm releases.",
        skills=["Python", "FastAPI", "PostgreSQL"], num_questions=3, difficulty="medium")
    ml = models.Job(
        recruiter_id=priya.id, title="Machine Learning Engineer", company="Northwind Labs", location="Remote",
        description="Ship models that predict delivery delays. Work with data engineers to put them in production "
                    "and watch them once they are live.",
        skills=["Python", "scikit-learn", "MLOps"], num_questions=3, difficulty="hard")
    front = models.Job(
        recruiter_id=priya.id, title="Frontend Engineer", company="Northwind Labs", location="Pune",
        description="Build the dispatcher dashboard in React. Accessibility and speed matter as much as looks.",
        skills=["React", "TypeScript", "CSS"], num_questions=2, difficulty="easy")
    closed = models.Job(
        recruiter_id=priya.id, title="DevOps Engineer", company="Northwind Labs", location="Bengaluru",
        description="This role has been filled.", skills=["Kubernetes"], is_open=False)
    db.add_all([backend, ml, front, closed])
    db.flush()

    def screened(candidate, evals, answers):
        overall = round(sum(e["overall"] for e in evals) / len(evals), 1)
        db.add(models.Application(
            job_id=backend.id, candidate_id=candidate.id, status="screened", questions=QUESTIONS,
            answers=answers, evaluations=evals, overall=overall,
            recommendation=hiring_recommendation(overall), submitted_at=datetime.now(timezone.utc)))

    screened(sana, [
        evaluation(9, 8, 7, "Precise and practical, with a clear order of investigation.",
                   ["Starts from EXPLAIN ANALYZE", "Mentions index selectivity"], ["Could cover connection pooling"]),
        evaluation(8, 8, 8, "Strong design using a token bucket with a shared store.",
                   ["Names the algorithm", "Handles distributed counters"], ["Skipped client-facing headers"]),
        evaluation(8, 7, 8, "Real incident with a convincing fix.",
                   ["Concrete example", "Explains the fix"], ["Add how you prevented a repeat"]),
    ], [
        "I'd start with EXPLAIN ANALYZE to see whether the planner is scanning instead of seeking, then check "
        "index selectivity and stale statistics before touching the query itself.",
        "A token bucket per API key, stored in Redis so every instance shares the counters, with a Lua script "
        "to keep the check and decrement atomic.",
        "Two workers both read a balance and wrote back. I added a row lock with SELECT FOR UPDATE and a test "
        "that hammered it from 20 threads.",
    ])
    screened(arjun, [
        evaluation(7, 6, 6, "Reasonable approach, light on detail.", ["Knows to use EXPLAIN"],
                   ["Name specific index types"]),
        evaluation(6, 5, 6, "Right idea but the design stays high level.", ["Mentions per-user limits"],
                   ["Explain where counters live"]),
        evaluation(6, 6, 5, "A plausible story without much depth.", ["Clear writing"], ["Give a real example"],
                   ai=True, reason="Generic phrasing with no concrete details."),
    ], [
        "I'd run EXPLAIN and add an index if needed.",
        "Limit requests per user per minute and return 429 when they go over.",
        "Race conditions happen when threads share data, so I'd use locks.",
    ])
    screened(dev, [
        evaluation(4, 3, 5, "Understands the goal but not the tooling.", ["Honest about gaps"], ["Learn EXPLAIN"]),
        evaluation(5, 4, 5, "Basic idea only.", ["Knows rate limits exist"], ["Study token bucket"]),
        evaluation(3, 3, 4, "Mostly theory.", ["Willing to learn"], ["Build a small project"]),
    ], [
        "I would make the query faster by adding indexes.",
        "Count the requests and block if too many.",
        "I have not hit one yet but I know it is when two things run together.",
    ])

    for a, b, status in [(maya, arjun, "accepted"), (sana, maya, "pending"), (maya, dev, "pending")]:
        db.add(models.Connection(requester_id=a.id, addressee_id=b.id, status=status))

    db.commit()
    print("Demo data loaded. Sign in as maya@demo.dev (candidate) or recruiter@demo.dev, password: " + PASSWORD)


if __name__ == "__main__":
    main()
