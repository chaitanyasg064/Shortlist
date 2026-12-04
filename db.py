"""Supabase persistence. Optional: the app runs fine without it."""
import logging

from config import settings

log = logging.getLogger(__name__)

supabase = None
if settings.supabase_url and settings.supabase_key:
    try:
        from supabase import create_client

        supabase = create_client(settings.supabase_url, settings.supabase_key)
    except Exception as exc:  # pragma: no cover - defensive
        log.warning("Could not initialise Supabase client: %s", exc)
else:
    log.info("SUPABASE_URL/SUPABASE_KEY not set - results will not be persisted.")


def save_interview(candidate_id: str, question: str, answer: str, result: dict) -> bool:
    """Persist one evaluated answer. Returns True if saved; never raises."""
    if supabase is None:
        return False

    structured = result.get("structured") or {}
    row = {
        "candidate_id": candidate_id,
        "question": question,
        "answer": answer,
        "evaluation": result.get("evaluation"),
    }
    if structured:
        row["score"] = structured.get("overall")

    try:
        supabase.table("interviews").insert(row).execute()
        return True
    except Exception as exc:
        log.warning("Failed to save interview: %s", exc)
        return False
