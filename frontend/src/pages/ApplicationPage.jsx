import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import Meter from "../components/Meter.jsx";
import { Loading, Notice, RecBadge, placeLine, useLoad } from "../components/ui.jsx";

const CRITERIA = [
  ["correctness", "Correctness"],
  ["depth", "Depth"],
  ["originality", "Originality"],
];

function Interview({ application, onDone }) {
  const [answers, setAnswers] = useState(() => application.questions.map(() => ""));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const answered = answers.filter((a) => a.trim()).length;

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onDone(await api.post(`/applications/${application.id}/submit`, { answers }));
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form className="stack" style={{ gap: 20 }} onSubmit={submit}>
      <div className="page-head" style={{ marginBottom: 0 }}>
        <div>
          <h1>{application.job.title}</h1>
          <p className="muted">{placeLine(application.job.company, application.job.location)}</p>
        </div>
      </div>

      <Notice>
        Answer in your own words. AI scores each answer for correctness, depth and originality, and the
        recruiter sees your answers and scores. You can submit once.
      </Notice>

      <div className="panel">
        {application.questions.map((q, i) => (
          <div className="question" key={i}>
            <span className="n" aria-hidden="true">
              {i + 1}
            </span>
            <div>
              <h3 id={`q${i}`}>{q}</h3>
              <textarea
                rows={5}
                aria-labelledby={`q${i}`}
                value={answers[i]}
                placeholder="Write your answer"
                onChange={(e) => setAnswers(answers.map((a, j) => (j === i ? e.target.value : a)))}
              />
            </div>
          </div>
        ))}
      </div>

      <Notice kind="error">{error}</Notice>
      <div className="spread">
        <span className="muted small">
          {answered} of {answers.length} answered. Blank answers score zero.
        </span>
        <button className="btn" disabled={busy || answered === 0}>
          {busy ? "Scoring your answers…" : "Submit answers"}
        </button>
      </div>
    </form>
  );
}

function Scorecard({ evaluation, recruiterView }) {
  return (
    <div className="stack" style={{ gap: 14 }}>
      <div className="stack" style={{ gap: 10 }}>
        {CRITERIA.map(([key, label]) => (
          <div className="score-line" key={key}>
            <span className="small">{label}</span>
            <Meter value={evaluation[key]} animate label={label} />
            <span className="value">{evaluation[key]}</span>
          </div>
        ))}
      </div>
      {evaluation.summary && !evaluation.mock && <p>{evaluation.summary}</p>}
      {(evaluation.strengths?.length > 0 || evaluation.improvements?.length > 0) && (
        <div className="two-col">
          <div>
            <strong className="small">Strengths</strong>
            <ul className="bullets">
              {evaluation.strengths.length ? evaluation.strengths.map((s) => <li key={s}>{s}</li>) : <li className="muted">None noted</li>}
            </ul>
          </div>
          <div>
            <strong className="small">To improve</strong>
            <ul className="bullets">
              {evaluation.improvements.length ? evaluation.improvements.map((s) => <li key={s}>{s}</li>) : <li className="muted">None noted</li>}
            </ul>
          </div>
        </div>
      )}
      {recruiterView && "ai_generated" in evaluation && (
        <p className="small cluster">
          <span className={`badge ${evaluation.ai_generated ? "warn" : "good"}`}>
            {evaluation.ai_generated ? "May be AI-written" : "Looks human-written"}
          </span>
          <span className="muted">{evaluation.ai_reason}</span>
        </p>
      )}
    </div>
  );
}

function Results({ application, recruiterView }) {
  const mock = application.evaluations.some((e) => e.mock);
  const backTo = recruiterView ? `/my-jobs/${application.job.id}` : "/applications";

  return (
    <div className="stack" style={{ gap: 20 }}>
      <Link to={backTo} className="small">
        {recruiterView ? "Back to applicants" : "Back to my applications"}
      </Link>

      <div className="panel stack" style={{ gap: 18 }}>
        <div className="spread" style={{ alignItems: "flex-start" }}>
          <div className="stack" style={{ gap: 6 }}>
            <h1 style={{ fontSize: "clamp(1.6rem, 3.4vw, 2.2rem)" }}>
              {recruiterView ? application.candidate.name : application.job.title}
            </h1>
            <p className="muted">
              {recruiterView ? (
                <>
                  Applied for {application.job.title}.{" "}
                  <Link to={`/in/${application.candidate.id}`}>View profile</Link>
                </>
              ) : (
                placeLine(application.job.company, application.job.location)
              )}
            </p>
          </div>
          <RecBadge value={application.recommendation} />
        </div>
        <div className="stack" style={{ gap: 10 }}>
          <div className="score-big">
            {application.overall}
            <small> / 10 overall</small>
          </div>
          <Meter value={application.overall} size="lg" animate label="Overall score" />
        </div>
        {mock && (
          <Notice>
            These scores are simulated because no AI key is configured on the server. Add GROQ_API_KEY to
            get real evaluations.
          </Notice>
        )}
      </div>

      {application.questions.map((q, i) => (
        <section className="panel stack" style={{ gap: 16 }} key={i} aria-label={`Question ${i + 1}`}>
          <div className="question">
            <span className="n" aria-hidden="true">
              {i + 1}
            </span>
            <div className="stack" style={{ gap: 10 }}>
              <h3 style={{ marginBottom: 0 }}>{q}</h3>
              <p
                className="prose muted"
                style={{ borderLeft: "3px solid var(--line)", paddingLeft: 14 }}
              >
                {application.answers[i]?.trim() || "No answer given."}
              </p>
            </div>
          </div>
          {application.evaluations[i] && (
            <Scorecard evaluation={application.evaluations[i]} recruiterView={recruiterView} />
          )}
        </section>
      ))}
    </div>
  );
}

function Waiting({ application }) {
  return (
    <div className="stack" style={{ gap: 20 }}>
      <Link to={`/my-jobs/${application.job.id}`} className="small">
        Back to applicants
      </Link>
      <div className="panel stack">
        <h1 style={{ fontSize: "clamp(1.6rem, 3.4vw, 2.2rem)" }}>{application.candidate.name}</h1>
        <Notice>
          Applied for {application.job.title} but hasn't submitted answers yet. Scores appear here as soon as
          they do.
        </Notice>
        <ol className="bullets">
          {application.questions.map((q) => (
            <li key={q}>{q}</li>
          ))}
        </ol>
      </div>
    </div>
  );
}

export default function ApplicationPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { data: application, error, loading, setData } = useLoad(() => api.get(`/applications/${id}`), [id]);

  if (loading && !application) return <Loading />;
  if (error)
    return (
      <div className="stack">
        <Notice kind="error">{error}</Notice>
        <div>
          <Link to="/jobs">Back to jobs</Link>
        </div>
      </div>
    );
  if (!application) return null;

  const isCandidate = application.candidate.id === user.id;
  if (application.status === "applied") {
    return isCandidate ? <Interview application={application} onDone={setData} /> : <Waiting application={application} />;
  }
  return <Results application={application} recruiterView={!isCandidate} />;
}
