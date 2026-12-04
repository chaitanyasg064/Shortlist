import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Avatar, Empty, Loading, Notice, useLoad } from "../components/ui.jsx";

function PersonRow({ person, children }) {
  return (
    <div className="row">
      <Avatar user={person} size={44} />
      <div className="row-main">
        <Link to={`/in/${person.id}`} className="row-title" style={{ display: "block", color: "inherit", textDecoration: "none" }}>
          {person.name}
        </Link>
        <div className="row-sub">{person.headline || (person.role === "recruiter" ? "Recruiter" : "No headline yet")}</div>
      </div>
      <div className="cluster">{children}</div>
    </div>
  );
}

function useDebounced(value, ms = 250) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

export default function Network() {
  const [tab, setTab] = useState("connections");
  const [query, setQuery] = useState("");
  const q = useDebounced(query);
  const [error, setError] = useState("");

  const connections = useLoad(() => api.get("/connections"));
  const requests = useLoad(() => api.get("/connections/requests"));
  const people = useLoad(() => (tab === "find" ? api.get(`/users?q=${encodeURIComponent(q)}`) : Promise.resolve(null)), [tab, q]);

  const incoming = requests.data?.incoming ?? [];
  const outgoing = requests.data?.outgoing ?? [];

  async function run(action) {
    setError("");
    try {
      await action();
      connections.reload();
      requests.reload();
      people.reload();
    } catch (e) {
      setError(e.message);
    }
  }

  const connect = (id) => run(() => api.post(`/connections/${id}`));
  const remove = (id) => run(() => api.del(`/connections/${id}`));

  const tabs = [
    ["connections", "Connections", connections.data?.length],
    ["requests", "Requests", incoming.length],
    ["find", "Find people"],
  ];

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Your network</h1>
          <p className="muted">Connect with people you've worked with or want to work with.</p>
        </div>
      </div>

      <div className="tabs" role="tablist" aria-label="Network sections">
        {tabs.map(([key, label, n]) => (
          <button key={key} role="tab" aria-selected={tab === key} onClick={() => setTab(key)}>
            {label}
            {n > 0 && <span className="count">{n}</span>}
          </button>
        ))}
      </div>

      <Notice kind="error">{error}</Notice>

      {tab === "connections" && (
        <>
          {!connections.data && connections.loading && <Loading />}
          {connections.data?.length === 0 && (
            <div className="rows">
              <Empty
                title="No connections yet"
                action={
                  <button className="btn" onClick={() => setTab("find")}>
                    Find people
                  </button>
                }
              >
                Search for people by name, headline or skill and send a request.
              </Empty>
            </div>
          )}
          {connections.data?.length > 0 && (
            <div className="rows">
              {connections.data.map((p) => (
                <PersonRow key={p.id} person={p}>
                  <button className="btn quiet small" onClick={() => remove(p.id)}>
                    Remove
                  </button>
                </PersonRow>
              ))}
            </div>
          )}
        </>
      )}

      {tab === "requests" && (
        <div className="stack" style={{ gap: 24 }}>
          {!requests.data && requests.loading && <Loading />}
          {requests.data && incoming.length === 0 && outgoing.length === 0 && (
            <div className="rows">
              <Empty title="No pending requests">When someone asks to connect, you'll see it here.</Empty>
            </div>
          )}
          {incoming.length > 0 && (
            <section className="stack" style={{ gap: 10 }}>
              <h3>Waiting for you</h3>
              <div className="rows">
                {incoming.map((r) => (
                  <PersonRow key={r.id} person={r.user}>
                    <button className="btn small" onClick={() => run(() => api.post(`/connections/requests/${r.id}/accept`))}>
                      Accept
                    </button>
                    <button className="btn ghost small" onClick={() => run(() => api.post(`/connections/requests/${r.id}/decline`))}>
                      Decline
                    </button>
                  </PersonRow>
                ))}
              </div>
            </section>
          )}
          {outgoing.length > 0 && (
            <section className="stack" style={{ gap: 10 }}>
              <h3>Sent by you</h3>
              <div className="rows">
                {outgoing.map((r) => (
                  <PersonRow key={r.id} person={r.user}>
                    <button className="btn ghost small" onClick={() => remove(r.user.id)}>
                      Withdraw
                    </button>
                  </PersonRow>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {tab === "find" && (
        <div className="stack">
          <label className="field" style={{ maxWidth: 420 }}>
            <span className="sr-only">Search people</span>
            <input
              type="search"
              placeholder="Search by name, headline, location or skill"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          {!people.data && people.loading && <Loading />}
          {people.data?.length === 0 && (
            <div className="rows">
              <Empty title="Nobody found">{q ? "Try another name or skill." : "No other members have joined yet."}</Empty>
            </div>
          )}
          {people.data?.length > 0 && (
            <div className="rows">
              {people.data.map((p) => {
                const state = p.connection.state;
                return (
                  <PersonRow key={p.id} person={p}>
                    {state === "none" && (
                      <button className="btn small" onClick={() => connect(p.id)}>
                        Connect
                      </button>
                    )}
                    {state === "pending_sent" && (
                      <button className="btn ghost small" onClick={() => remove(p.id)}>
                        Withdraw request
                      </button>
                    )}
                    {state === "pending_received" && (
                      <button className="btn small" onClick={() => connect(p.id)}>
                        Accept request
                      </button>
                    )}
                    {state === "connected" && <span className="badge good">Connected</span>}
                  </PersonRow>
                );
              })}
            </div>
          )}
        </div>
      )}
    </>
  );
}
