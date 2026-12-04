"""Streamlit front end for the AI Hiring Agent."""
import uuid

import requests
import streamlit as st

from config import settings

API_URL = settings.api_url

st.set_page_config(page_title="AI Hiring Agent", page_icon="🤖", layout="wide")


def api_post(path: str, payload: dict, timeout: int = 60):
    """POST to the backend; returns parsed JSON or None (after showing an error)."""
    try:
        res = requests.post(f"{API_URL}{path}", json=payload, timeout=timeout)
    except requests.exceptions.RequestException as exc:
        st.error(f"Could not reach backend: {exc}")
        return None
    if res.status_code != 200:
        st.error(f"Request failed ({res.status_code}): {res.text}")
        return None
    return res.json()


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    num_questions = st.slider("Number of questions", 1, 10, 3)
    difficulty = st.select_slider("Difficulty", ["easy", "medium", "hard"], value="medium")
    st.divider()
    try:
        status = requests.get(API_URL, timeout=3).json()
    except requests.exceptions.RequestException:
        st.error(f"Backend unreachable at {API_URL}.\nStart it with: uvicorn app:app --reload")
        st.stop()
    st.caption(f"Model: `{status.get('model')}`")
    st.success("Groq connected") if status.get("llm_configured") else st.warning("Mock mode (no GROQ_API_KEY)")
    st.success("Database connected") if status.get("supabase_configured") else st.info("Results not persisted")

if "candidate_id" not in st.session_state:
    st.session_state["candidate_id"] = f"cand_{uuid.uuid4().hex[:8]}"

st.title("🤖 AI Hiring Agent")
st.caption("AI-powered technical screening: generate questions, evaluate answers, get a hiring recommendation.")

# ---------------------------------------------------------------- step 1
skills = st.text_input("Candidate skills", placeholder="e.g. Python, FastAPI, system design")

if st.button("Start Interview", type="primary"):
    if not skills.strip():
        st.warning("Please enter at least one skill.")
    else:
        with st.spinner("Generating questions..."):
            data = api_post(
                "/start_interview",
                {"skills": skills, "num_questions": num_questions, "difficulty": difficulty},
            )
        if data:
            st.session_state["questions"] = data["questions"]
            st.session_state.pop("results", None)
            for key in [k for k in st.session_state if k.startswith("ans_")]:
                del st.session_state[key]

# ---------------------------------------------------------------- step 2
if "questions" in st.session_state:
    st.subheader("Interview Questions")
    answers = []
    for i, q in enumerate(st.session_state["questions"]):
        st.markdown(f"**Q{i + 1}. {q}**")
        answers.append(st.text_area("Your answer", key=f"ans_{i}", height=120, label_visibility="collapsed"))

    # ------------------------------------------------------------ step 3
    if st.button("Submit Answers", type="primary"):
        results = []
        progress = st.progress(0.0, text="Evaluating answers...")
        for i, (q, a) in enumerate(zip(st.session_state["questions"], answers)):
            if a.strip():
                out = api_post(
                    "/evaluate",
                    {"candidate_id": st.session_state["candidate_id"], "question": q, "answer": a},
                )
                if out:
                    results.append((i, q, out))
            progress.progress((i + 1) / len(answers), text="Evaluating answers...")
        progress.empty()
        st.session_state["results"] = results

# ---------------------------------------------------------------- results
if st.session_state.get("results"):
    st.divider()
    st.subheader("Evaluation Results")
    overall_scores = []

    for i, q, out in st.session_state["results"]:
        ev = out.get("structured")
        with st.expander(f"Question {i + 1}: {q}", expanded=True):
            if not ev:
                st.write(out["evaluation"])
                continue
            overall_scores.append(ev["overall"])
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Correctness", f"{ev['correctness']}/10")
            c2.metric("Depth", f"{ev['depth']}/10")
            c3.metric("Originality", f"{ev['originality']}/10")
            c4.metric("Overall", f"{ev['overall']}/10")
            st.progress(ev["overall"] / 10)
            st.write(f"**Summary:** {ev['summary']}")
            left, right = st.columns(2)
            left.markdown("**Strengths**\n" + "\n".join(f"- {s}" for s in ev["strengths"]))
            right.markdown("**To improve**\n" + "\n".join(f"- {s}" for s in ev["improvements"]))
            flag = "⚠️ Possibly AI-generated" if ev["ai_generated"] else "✅ Looks human-written"
            st.caption(f"{flag} - {ev['ai_reason']}")
            if ev.get("mock"):
                st.caption("Mock evaluation (no live model).")

    if overall_scores:
        summary = api_post("/summary", {"scores": overall_scores})
        if summary:
            st.divider()
            m1, m2 = st.columns(2)
            m1.metric("Overall score", f"{summary['overall']}/10")
            m2.metric("Recommendation", summary["recommendation"])
