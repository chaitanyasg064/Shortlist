import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import Meter from "../components/Meter.jsx";
import { Avatar, Empty, Loading, Notice, RecBadge, StatusBadge, placeLine, useLoad } from "../components/ui.jsx";

export default function Applicants() {
  const { id } = useParams();
  const { data, error, loading, setData } = useLoad(() => api.get(`/jobs/${id}/applications`), [id]);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");

  if (loading && !data) return <Loading />;
  if (error) return <Notice kind="error">{error}</Notice>;
  if (!data) return null;

  const { job, applications } = data;

  async function toggleOpen() {
    setBusy(true);
    setActionError("");
    try {
      const updated = await api.patch(`/jobs/${job.id}`, { is_open: !job.is_open });
      setData({ ...data, job: updated });
    } catch (e) {
      setActionError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <Link to="/my-jobs" className="small">
        Back to my postings
      </Link>
      <div className="page-head" style={{ marginTop: 12 }}>
        <div>
          <div className="cluster">
            <h1>{job.title}</h1>
            <span className={`badge ${job.is_open ? "good" : ""}`}>{job.is_open ? "Open" : "Closed"}</span>
          </div>
          <p className="muted">{placeLine(job.company, job.location)}</p>
        </div>
        <div className="cluster">
          <Link className="btn ghost" to={`/jobs/${job.id}`}>
            View posting
          </Link>
          <button className="btn ghost" onClick={toggleOpen} disabled={busy}>
            {job.is_open ? "Close applications" : "Reopen applications"}
          </button>
        </div>
      </div>

      <Notice kind="error">{actionError}</Notice>

      {applications.length === 0 ? (
        <div className="rows">
          <Empty title="No applicants yet">Candidates who apply will show up here, best score first.</Empty>
        </div>
      ) : (
        <div className="rows">
          {applications.map((a) => (
            <Link key={a.id} to={`/applications/${a.id}`} className="row">
              <Avatar user={a.candidate} />
              <div className="row-main">
                <div className="row-title">{a.candidate.name}</div>
                <div className="row-sub">{a.candidate.headline || "No headline yet"}</div>
              </div>
              {a.status === "screened" ? (
                <>
                  <div className="mini-score" aria-hidden="true">
                    <div className="num">{a.overall}/10</div>
                    <Meter value={a.overall} size="sm" />
                  </div>
                  <span className="rec-col">
                    <RecBadge value={a.recommendation} />
                  </span>
                </>
              ) : (
                <span className="rec-col">
                  <StatusBadge application={a} />
                </span>
              )}
            </Link>
          ))}
        </div>
      )}
    </>
  );
}
