"""Turn ORM objects into JSON-ready dicts (keeps routers short)."""
import models


def _iso(value):
    return value.isoformat() if value else None


def user_public(u: models.User) -> dict:
    return {
        "id": u.id,
        "name": u.name,
        "headline": u.headline or "",
        "location": u.location or "",
        "role": u.role,
        "skills": u.skills or [],
    }


def user_full(u: models.User) -> dict:
    data = user_public(u)
    data.update(
        about=u.about or "",
        created_at=_iso(u.created_at),
        experiences=[
            {"id": e.id, "title": e.title, "company": e.company, "start": e.start, "end": e.end,
             "description": e.description}
            for e in u.experiences
        ],
        educations=[
            {"id": e.id, "school": e.school, "degree": e.degree, "year": e.year} for e in u.educations
        ],
    )
    return data


def job_out(job: models.Job) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location or "",
        "description": job.description,
        "skills": job.skills or [],
        "num_questions": job.num_questions,
        "difficulty": job.difficulty,
        "is_open": job.is_open,
        "created_at": _iso(job.created_at),
        "recruiter": {"id": job.recruiter.id, "name": job.recruiter.name},
    }


def application_summary(a: models.Application) -> dict:
    return {
        "id": a.id,
        "status": a.status,
        "overall": a.overall,
        "recommendation": a.recommendation,
        "created_at": _iso(a.created_at),
        "submitted_at": _iso(a.submitted_at),
    }


def application_out(a: models.Application, recruiter_view: bool) -> dict:
    """Full application. Candidates do not see the AI-detection verdict."""
    evaluations = []
    for ev in a.evaluations or []:
        ev = dict(ev)
        if not recruiter_view:
            ev.pop("ai_generated", None)
            ev.pop("ai_reason", None)
        evaluations.append(ev)
    data = application_summary(a)
    data.update(
        job=job_out(a.job),
        candidate=user_public(a.candidate),
        questions=a.questions or [],
        answers=a.answers or [],
        evaluations=evaluations,
    )
    return data
