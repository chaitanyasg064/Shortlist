import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Empty, Loading, Notice, placeLine, useLoad } from "../components/ui.jsx";

export default function MyJobs() {
  const { data, error, loading } = useLoad(() => api.get("/jobs?mine=true"));

  return (
    <>
      <div className="page-head">
        <div>
          <h1>My postings</h1>
          <p className="muted">Open a posting to see applicants ranked by their screening score.</p>
        </div>
        <Link className="btn" to="/post">
          Post a job
        </Link>
      </div>

      <Notice kind="error">{error}</Notice>
      {!data && loading && <Loading />}
      {data && data.length === 0 && (
        <div className="rows">
          <Empty
            title="You haven't posted a job yet"
            action={
              <Link className="btn" to="/post">
                Post your first job
              </Link>
            }
          >
            Add a role and Shortlist screens every applicant with AI-written questions.
          </Empty>
        </div>
      )}
      {data && data.length > 0 && (
        <div className="rows">
          {data.map((job) => (
            <Link key={job.id} to={`/my-jobs/${job.id}`} className="row">
              <div className="row-main">
                <div className="row-title">{job.title}</div>
                <div className="row-sub">{placeLine(job.company, job.location)}</div>
              </div>
              <span className="muted small">
                {job.applicant_count} applicant{job.applicant_count === 1 ? "" : "s"}
              </span>
              <span className={`badge ${job.is_open ? "good" : ""}`}>{job.is_open ? "Open" : "Closed"}</span>
            </Link>
          ))}
        </div>
      )}
    </>
  );
}
