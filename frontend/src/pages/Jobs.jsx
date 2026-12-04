import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import {
  BackLink,
  Empty,
  Loading,
  Notice,
  RecBadge,
  Skills,
  StatusBadge,
  placeLine,
  useLoad,
} from "../components/ui.jsx";

function useDebounced(value, ms = 250) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

function JobRow({ job, selected }) {
  const mine = job.my_application;
  return (
    <Link to={`/jobs/${job.id}`} className={`row ${selected ? "selected" : ""}`} aria-current={selected ? "page" : undefined}>
      <div className="row-main">
        <div className="row-title">{job.title}</div>
        <div className="row-sub">{placeLine(job.company, job.location)}</div>
      </div>
      {mine && <StatusBadge application={mine} />}
    </Link>
  );
}

function JobDetail({ id }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { data: job, error, loading } = useLoad(() => api.get(`/jobs/${id}`), [id]);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");

  if (loading && !job) return <Loading />;
  if (error) return <Notice kind="error">{error}</Notice>;
  if (!job) return null;

  const mine = job.my_application;

  async function apply() {
    setBusy(true);
    setActionError("");
    try {
      const application = await api.post(`/jobs/${job.id}/apply`);
      navigate(`/applications/${application.id}`);
    } catch (e) {
      setActionError(e.message);
      setBusy(false);
    }
  }

  let action = null;
  if (user.role === "candidate") {
    if (!mine && !job.is_open) {
      action = <Notice>This job is no longer accepting applications.</Notice>;
    } else if (!mine) {
      action = (
        <button className="btn" onClick={apply} disabled={busy}>
          {busy ? "Preparing your questions…" : "Apply and start screening"}
        </button>
      );
    } else if (mine.status === "applied") {
      action = (
        <Link className="btn" to={`/applications/${mine.id}`}>
          Continue screening
        </Link>
      );
    } else {
      action = (
        <Link className="btn ghost" to={`/applications/${mine.id}`}>
          View your result
        </Link>
      );
    }
  } else if (job.is_owner) {
    action = (
      <Link className="btn" to={`/my-jobs/${job.id}`}>
        View applicants
      </Link>
    );
  } else {
    action = <p className="muted small">Recruiters can browse jobs but only candidates can apply.</p>;
  }

  return (
    <article className="panel stack" style={{ gap: 20 }}>
      <BackLink to="/jobs">Back to all jobs</BackLink>
      <div className="stack" style={{ gap: 8 }}>
        <div className="cluster">
          <h2>{job.title}</h2>
          {!job.is_open && <span className="badge">Closed</span>}
        </div>
        <p className="muted">{placeLine(job.company, job.location)}</p>
        <p className="muted small">Posted by {job.recruiter.name}</p>
      </div>
      <Skills items={job.skills} />
      <p className="prose">{job.description}</p>
      <hr className="divider" style={{ margin: 0 }} />
      <p className="muted small">
        Screening: {job.num_questions} {job.difficulty} question{job.num_questions === 1 ? "" : "s"}, scored by AI.
        {mine?.status === "screened" && (
          <>
            {" "}
            Your result: {mine.overall}/10 <RecBadge value={mine.recommendation} />
          </>
        )}
      </p>
      <Notice kind="error">{actionError}</Notice>
      <div>{action}</div>
    </article>
  );
}

export default function Jobs() {
  const { id } = useParams();
  const [query, setQuery] = useState("");
  const q = useDebounced(query);
  const { data: jobs, error, loading } = useLoad(() => api.get(`/jobs?q=${encodeURIComponent(q)}`), [q]);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Jobs</h1>
          <p className="muted">Apply to a role and answer a short, AI-scored interview.</p>
        </div>
        <label className="field" style={{ minWidth: 260 }}>
          <span className="sr-only">Search jobs</span>
          <input
            type="search"
            placeholder="Search title, company or skill"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
      </div>

      <div className={`split ${id ? "has-selection" : ""}`}>
        <section className="list" aria-label="Open jobs">
          {error && <Notice kind="error">{error}</Notice>}
          {!jobs && loading && <Loading />}
          {jobs && jobs.length === 0 && (
            <div className="rows">
              <Empty title={q ? "No jobs match your search" : "No open jobs yet"}>
                {q ? "Try a different word, or clear the search." : "Recruiters haven't posted anything yet. Check back soon."}
              </Empty>
            </div>
          )}
          {jobs && jobs.length > 0 && (
            <div className="rows">
              {jobs.map((job) => (
                <JobRow key={job.id} job={job} selected={String(job.id) === id} />
              ))}
            </div>
          )}
        </section>

        <section className="detail" aria-label="Job details">
          {id ? (
            <JobDetail key={id} id={id} />
          ) : (
            <div className="panel">
              <Empty title="Pick a job">Select one from the list to read the description and apply.</Empty>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
