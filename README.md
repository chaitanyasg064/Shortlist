# Shortlist: AI hiring agent with a professional network

![CI](https://github.com/chaitanyasg064/Ai-HiringAgent/actions/workflows/ci.yml/badge.svg)

A small LinkedIn-style product built around an AI screening engine. People sign up, build a profile and connect with each other. Recruiters post jobs. Candidates apply and answer AI-written interview questions, an LLM scores each answer, and the recruiter sees applicants ranked by score.

The original screening engine (question generation, structured evaluation, AI-written-answer detection) is still the core. It now sits behind accounts, jobs and a network.

## Features

**Accounts and profiles**
- Sign up as a candidate or a recruiter, sign in with a signed token
- Profile with headline, about, location, skills, experience and education
- Search people by name, headline, location or skill

**Jobs and AI screening**
- Recruiters post jobs with skills, number of questions (1 to 5) and difficulty
- Applying generates role-specific questions once and keeps them, so a candidate can resume
- Each answer is scored on correctness, depth and originality, with strengths and improvements
- Recruiters get a ranked applicant list, a hiring recommendation and a per-answer AI-written check
- Candidates do not see the AI-written verdict about their own answers

**Connections**
- Send, accept, decline and withdraw requests; remove a connection
- If two people request each other, the second request completes the connection

**Quality**
- Works with no API key: questions and scores are simulated and clearly labelled
- 31 backend tests (the model is stubbed, so no network or key is needed)
- GitHub Actions runs the backend tests and the React build on every push

## Architecture

```
React (Vite)  --/api-->  FastAPI
                          |- routers/    auth, profiles, jobs + applications, connections
                          |- screening.py  scores all answers of an application in parallel
                          |- interview.py  prompts, JSON parsing, score clamping, recommendation
                          |- llm.py        the only module that talks to Groq (OpenAI-compatible SDK)
                          |- security.py   PBKDF2 password hashing, JWT, role checks
                          |- models.py     SQLAlchemy tables, SQLite by default
                          `- config.py     typed settings from environment variables
```

The Streamlit app (`ui.py`) and the root endpoints (`/start_interview`, `/evaluate`, `/summary`) from the first version still work.

### Data model

`users` has many `experiences` and `educations`. A recruiter has many `jobs`. A `job` has many `applications` (unique per job and candidate), and an application stores the questions, answers, evaluations, overall score and recommendation as JSON. `connections` holds one row per pair with a `pending` or `accepted` status.

### API

All routes below are under `/api`. Everything except sign-up and sign-in needs `Authorization: Bearer <token>`. Interactive docs are at `http://127.0.0.1:8000/docs`.

| Area | Routes |
| --- | --- |
| Auth | `POST /auth/signup`, `POST /auth/login`, `GET /auth/me` |
| Profiles | `GET /users?q=`, `GET /users/{id}`, `PUT /users/me`, `POST` and `DELETE /users/me/experience`, `POST` and `DELETE /users/me/education` |
| Jobs | `GET /jobs?q=&mine=`, `POST /jobs`, `GET /jobs/{id}`, `PATCH /jobs/{id}`, `POST /jobs/{id}/apply`, `GET /jobs/{id}/applications` |
| Applications | `GET /applications/mine`, `GET /applications/{id}`, `POST /applications/{id}/submit` |
| Connections | `GET /connections`, `GET /connections/requests`, `POST /connections/{user_id}`, `DELETE /connections/{user_id}`, `POST /connections/requests/{id}/accept`, `POST /connections/requests/{id}/decline` |

## Run it

You need Python 3.11 or newer and Node 20 or newer.

### Windows (Command Prompt), inside the project folder

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python seed.py
uvicorn app:app --reload
```

Open a second Command Prompt in the same folder:

```bat
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

On macOS or Linux, activate with `source .venv/bin/activate` and copy with `cp .env.example .env`.

### Real AI instead of simulated scores

Put your key in `.env` and restart the backend:

```
GROQ_API_KEY=your-key-here
```

Get a key at https://console.groq.com/keys. If the default model is not available to your account, set `GROQ_MODEL` to any model listed in your Groq console.

### Demo accounts

`python seed.py` loads fictional people, four jobs, three screened applicants and a few connections. Every account uses the password `password123`.

- `maya@demo.dev` is a candidate with no applications yet, so you can apply live
- `recruiter@demo.dev` owns the jobs and sees the ranked applicants

To start over, delete `hiring.db` and run `python seed.py` again.

### Tests and build

```bat
pytest -q
cd frontend
npm run build
```

## Design decisions

- **One LLM boundary.** `llm.py` is the only file that calls the model, so changing provider means editing one file and tests replace one function.
- **Never trust model output.** The evaluation JSON is extracted defensively, scores are clamped to 0 to 10, and a malformed reply falls back to a clearly labelled simulated score.
- **Fail soft.** No key or an API outage degrades to simulated scores instead of an error.
- **Authorisation is checked on every route.** Role checks (`require_role`), ownership checks (a recruiter only sees their own applicants) and application visibility are covered by tests, including the negative cases.
- **Questions are generated once.** They are stored with the application, so refreshing the page or coming back later cannot change what a candidate is asked.
- **Answers are scored in parallel**, so a five-question screening takes about as long as one.
- **Score meter.** Every score in the UI is a ten-segment meter. A 5.9 shows five full segments and a sixth filled nine-tenths of the way, so small ranking differences stay visible.

## Known limits

- SQLite is the default and fine for a demo. For real use set `DATABASE_URL` to Postgres and add a migration tool such as Alembic.
- People search filters in Python over the first 500 profiles by name. It would move to database full-text search at scale.
- Tokens last 24 hours and there is no refresh or revoke flow.
- There is no rate limiting on sign-in or on the AI endpoints yet.
- Scores come from an LLM, so they are decision support for a recruiter, not a verdict. The AI-written check in particular is a heuristic and can be wrong.

## Roadmap

Feed with posts and comments, messaging, notifications, resume upload, email verification and password reset, rate limiting, Alembic migrations.

## Author

Chaitanya S G
