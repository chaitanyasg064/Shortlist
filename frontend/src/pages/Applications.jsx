import { Link } from "react-router-dom";
import { api } from "../api.js";
import Meter from "../components/Meter.jsx";
import { Empty, Loading, Notice, RecBadge, StatusBadge, placeLine, useLoad } from "../components/ui.jsx";

export default function Applications() {
  const { data, error, loading } = useLoad(() => api.get("/applications/mine"));

  return (
    <>
      <div className="page-head">
        <div>
          <h1>My applications</h1>
          <p className="muted">Finish any screening in progress, or review your scores.</p>
        </div>
      </div>

      <Notice kind="error">{error}</Notice>
      {!data && loading && <Loading />}
      {data && data.length === 0 && (
        <div className="rows">
          <Empty
            title="You haven't applied to anything yet"
            action={
              <Link className="btn" to="/jobs">
                Browse jobs
              </Link>
            }
          >
            Pick a role, answer a few questions and your score shows up here.
          </Empty>
        </div>
      )}
      {data && data.length > 0 && (
        <div className="rows">
          {data.map((a) => (
            <Link key={a.id} to={`/applications/${a.id}`} className="row">
              <div className="row-main">
                <div className="row-title">{a.job.title}</div>
                <div className="row-sub">{placeLine(a.job.company, a.job.location)}</div>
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
