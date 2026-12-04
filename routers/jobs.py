from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

import models
import screening
from database import get_db
from schemas import JobIn, JobPatch, SubmitIn
from security import current_user, require_role
from serializers import application_out, application_summary, job_out, user_public

router = APIRouter(prefix="/jobs", tags=["jobs"])
applications_router = APIRouter(prefix="/applications", tags=["applications"])


def _get_job(db: Session, job_id: int) -> models.Job:
    job = db.get(models.Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


def _my_application(db: Session, job_id: int, user_id: int) -> models.Application | None:
    return (
        db.query(models.Application)
        .filter(models.Application.job_id == job_id, models.Application.candidate_id == user_id)
        .first()
    )


# ------------------------------------------------------------------- jobs
@router.get("")
def list_jobs(
    q: str = Query("", max_length=100),
    mine: bool = False,
    user: models.User = Depends(current_user),
    db: Session = Depends(get_db),
):
    query = db.query(models.Job)
    if mine:
        query = query.filter(models.Job.recruiter_id == user.id)
    else:
        query = query.filter(models.Job.is_open.is_(True))
    # joinedload fetches each job's recruiter in the same query (avoids one query per row).
    jobs = query.options(joinedload(models.Job.recruiter)).order_by(models.Job.id.desc()).limit(200).all()

    needle = q.strip().lower()
    applied = {
        a.job_id: a
        for a in db.query(models.Application).filter(models.Application.candidate_id == user.id).all()
    }
    counts: dict[int, int] = {}
    if mine:
        for (job_id,) in db.query(models.Application.job_id).filter(
            models.Application.job_id.in_([j.id for j in jobs] or [0])
        ):
            counts[job_id] = counts.get(job_id, 0) + 1

    out = []
    for job in jobs:
        haystack = " ".join([job.title, job.company, job.location or "", *(job.skills or [])]).lower()
        if needle and needle not in haystack:
            continue
        item = job_out(job)
        application = applied.get(job.id)
        item["my_application"] = application_summary(application) if application else None
        if mine:
            item["applicant_count"] = counts.get(job.id, 0)
        out.append(item)
    return out


@router.post("", status_code=201)
def create_job(data: JobIn, user: models.User = Depends(require_role("recruiter")), db: Session = Depends(get_db)):
    job = models.Job(recruiter_id=user.id, **data.model_dump())
    db.add(job)
    db.commit()
    return job_out(job)


@router.get("/{job_id}")
def get_job(job_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    job = _get_job(db, job_id)
    item = job_out(job)
    application = _my_application(db, job.id, user.id)
    item["my_application"] = application_summary(application) if application else None
    item["is_owner"] = job.recruiter_id == user.id
    return item


@router.patch("/{job_id}")
def update_job(job_id: int, data: JobPatch, user: models.User = Depends(require_role("recruiter")),
               db: Session = Depends(get_db)):
    job = _get_job(db, job_id)
    if job.recruiter_id != user.id:
        raise HTTPException(status_code=403, detail="This is not your job posting.")
    job.is_open = data.is_open
    db.commit()
    return job_out(job)


@router.post("/{job_id}/apply")
def apply(job_id: int, user: models.User = Depends(require_role("candidate")), db: Session = Depends(get_db)):
    """Start (or resume) an application. Questions are generated once and then kept."""
    job = _get_job(db, job_id)
    existing = _my_application(db, job.id, user.id)
    if existing is not None:
        return application_out(existing, recruiter_view=False)
    if not job.is_open:
        raise HTTPException(status_code=409, detail="This job is no longer accepting applications.")

    application = models.Application(
        job_id=job.id, candidate_id=user.id, questions=screening.questions_for_job(job)
    )
    db.add(application)
    db.commit()
    return application_out(application, recruiter_view=False)


@router.get("/{job_id}/applications")
def job_applications(job_id: int, user: models.User = Depends(require_role("recruiter")),
                     db: Session = Depends(get_db)):
    job = _get_job(db, job_id)
    if job.recruiter_id != user.id:
        raise HTTPException(status_code=403, detail="This is not your job posting.")
    rows = db.query(models.Application).filter(models.Application.job_id == job.id).all()
    # Screened candidates first, best score at the top.
    rows.sort(key=lambda a: (a.overall is None, -(a.overall or 0), a.id))
    return {
        "job": job_out(job),
        "applications": [
            {**application_summary(a), "candidate": user_public(a.candidate)} for a in rows
        ],
    }


# ----------------------------------------------------------- applications
@applications_router.get("/mine")
def my_applications(user: models.User = Depends(require_role("candidate")), db: Session = Depends(get_db)):
    rows = (
        db.query(models.Application)
        .filter(models.Application.candidate_id == user.id)
        .order_by(models.Application.id.desc())
        .all()
    )
    return [{**application_summary(a), "job": job_out(a.job)} for a in rows]


@applications_router.get("/{application_id}")
def get_application(application_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    application = db.get(models.Application, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    is_candidate = application.candidate_id == user.id
    is_recruiter = application.job.recruiter_id == user.id
    if not (is_candidate or is_recruiter):
        raise HTTPException(status_code=404, detail="Application not found.")
    return application_out(application, recruiter_view=is_recruiter)


@applications_router.post("/{application_id}/submit")
def submit_application(application_id: int, data: SubmitIn, user: models.User = Depends(require_role("candidate")),
                       db: Session = Depends(get_db)):
    application = db.get(models.Application, application_id)
    if application is None or application.candidate_id != user.id:
        raise HTTPException(status_code=404, detail="Application not found.")
    if application.status == "screened":
        raise HTTPException(status_code=409, detail="You have already submitted your answers.")
    if len(data.answers) != len(application.questions):
        raise HTTPException(
            status_code=422, detail=f"Send exactly {len(application.questions)} answers, one per question."
        )

    evaluations, overall, recommendation = screening.score_answers(application.questions, data.answers)
    application.answers = data.answers
    application.evaluations = evaluations
    application.overall = overall
    application.recommendation = recommendation
    application.status = "screened"
    application.submitted_at = datetime.now(timezone.utc)
    db.commit()
    return application_out(application, recruiter_view=False)
