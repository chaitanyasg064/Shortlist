"""FastAPI backend for the AI Hiring Agent.

Original screening endpoints stay at the root. The social and jobs product
lives under /api (auth, profiles, jobs, applications, connections).
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import db
import llm
from config import settings
from database import init_db
from interview import (
    DIFFICULTIES,
    evaluate_answer,
    generate_questions,
    hiring_recommendation,
)
from routers import auth, connections, jobs, profiles

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if settings.jwt_secret.startswith("dev-only-secret"):
        logging.getLogger(__name__).warning("JWT_SECRET is not set - using an insecure dev default.")
    yield


app = FastAPI(title="AI Hiring Agent", version="3.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (auth, profiles, connections, jobs):
    app.include_router(module.router, prefix="/api")
app.include_router(jobs.applications_router, prefix="/api")


class StartInput(BaseModel):
    skills: str = Field(..., min_length=1, max_length=200)
    num_questions: int = Field(3, ge=1, le=10)
    difficulty: str = Field("medium")


class EvalInput(BaseModel):
    candidate_id: str = Field(..., min_length=1, max_length=100)
    question: str = Field(..., min_length=1, max_length=1000)
    answer: str = Field(..., max_length=8000)


class SummaryInput(BaseModel):
    scores: list[float] = Field(..., min_length=1)


@app.get("/")
def home():
    return {
        "message": "Backend is running",
        "llm_provider": "groq",
        "model": settings.groq_model,
        "llm_configured": llm.client is not None,
        "supabase_configured": db.supabase is not None,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/status")
def api_status():
    """Public status for the React app: is the AI live or in mock mode?"""
    return {"llm_configured": llm.client is not None, "model": settings.groq_model}


@app.post("/start_interview")
def start_interview(data: StartInput):
    if data.difficulty not in DIFFICULTIES:
        raise HTTPException(status_code=422, detail=f"difficulty must be one of {DIFFICULTIES}")
    questions = generate_questions(data.skills, data.num_questions, data.difficulty)
    return {"questions": questions, "difficulty": data.difficulty}


@app.post("/evaluate")
def evaluate(data: EvalInput):
    result = evaluate_answer(data.question, data.answer)
    # Persistence is best-effort: the candidate still gets their evaluation.
    result["saved"] = db.save_interview(data.candidate_id, data.question, data.answer, result)
    return result


@app.post("/summary")
def summary(data: SummaryInput):
    overall = round(sum(data.scores) / len(data.scores), 1)
    return {"overall": overall, "recommendation": hiring_recommendation(overall)}
