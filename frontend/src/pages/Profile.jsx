import { useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Avatar, Empty, Field, Loading, Notice, Skills, SkillsInput, useLoad } from "../components/ui.jsx";

const blankExperience = { title: "", company: "", start: "", end: "", description: "" };
const blankEducation = { school: "", degree: "", year: "" };

function ConnectionAction({ profile, onChange }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const { state } = profile.connection;

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
      onChange();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  const connect = () => run(() => api.post(`/connections/${profile.id}`));
  const remove = () => run(() => api.del(`/connections/${profile.id}`));

  return (
    <div className="stack" style={{ gap: 8, alignItems: "flex-start" }}>
      {state === "none" && (
        <button className="btn" disabled={busy} onClick={connect}>
          Connect
        </button>
      )}
      {state === "pending_sent" && (
        <button className="btn ghost" disabled={busy} onClick={remove}>
          Withdraw request
        </button>
      )}
      {state === "pending_received" && (
        <button className="btn" disabled={busy} onClick={connect}>
          Accept request
        </button>
      )}
      {state === "connected" && (
        <div className="cluster">
          <span className="badge good">Connected</span>
          <button className="btn quiet small" disabled={busy} onClick={remove}>
            Remove
          </button>
        </div>
      )}
      <Notice kind="error">{error}</Notice>
    </div>
  );
}

function EditDetails({ profile, onSaved, onCancel }) {
  const [form, setForm] = useState({
    name: profile.name,
    headline: profile.headline,
    location: profile.location,
    about: profile.about,
    skills: profile.skills,
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function save(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onSaved(await api.put("/users/me", form));
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form className="stack" style={{ gap: 16 }} onSubmit={save}>
      <div className="form-grid">
        <Field label="Name">
          <input type="text" value={form.name} onChange={set("name")} required />
        </Field>
        <Field label="Location">
          <input type="text" value={form.location} onChange={set("location")} />
        </Field>
        <Field label="Headline" className="wide">
          <input type="text" value={form.headline} onChange={set("headline")} placeholder="Backend engineer who ships" />
        </Field>
        <Field label="About" className="wide">
          <textarea rows={5} value={form.about} onChange={set("about")} />
        </Field>
        <div className="field wide">
          <span>Skills</span>
          <SkillsInput value={form.skills} onChange={(skills) => setForm({ ...form, skills })} />
        </div>
      </div>
      <Notice kind="error">{error}</Notice>
      <div className="cluster">
        <button className="btn" disabled={busy}>
          {busy ? "Saving…" : "Save profile"}
        </button>
        <button type="button" className="btn ghost" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}

function AddForm({ fields, initial, submitLabel, onSubmit, onCancel }) {
  const [form, setForm] = useState(initial);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await onSubmit(form);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form className="stack" style={{ gap: 16, marginTop: 16 }} onSubmit={submit}>
      <div className="form-grid">
        {fields.map(({ key, label, wide, area, hint }) => (
          <Field key={key} label={label} hint={hint} className={wide ? "wide" : ""}>
            {area ? (
              <textarea rows={3} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
            ) : (
              <input
                type="text"
                value={form[key]}
                onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                required={fields.find((f) => f.key === key)?.required}
              />
            )}
          </Field>
        ))}
      </div>
      <Notice kind="error">{error}</Notice>
      <div className="cluster">
        <button className="btn" disabled={busy}>
          {busy ? "Saving…" : submitLabel}
        </button>
        <button type="button" className="btn ghost" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}

export default function Profile() {
  const { id } = useParams();
  const { user, setUser } = useAuth();
  const self = !id || Number(id) === user.id;
  const { data: profile, error, loading, setData, reload } = useLoad(
    () => api.get(self ? "/auth/me" : `/users/${id}`),
    [id, self],
  );
  const [editing, setEditing] = useState(false);
  const [adding, setAdding] = useState(null); // "experience" | "education" | null
  const [actionError, setActionError] = useState("");

  if (loading && !profile) return <Loading />;
  if (error) return <Notice kind="error">{error}</Notice>;
  if (!profile) return null;

  const saved = (next) => {
    setData((prev) => ({ ...prev, ...next }));
    setUser(next);
    setEditing(false);
    setAdding(null);
  };

  async function removeItem(kind, itemId) {
    setActionError("");
    try {
      saved(await api.del(`/users/me/${kind}/${itemId}`));
    } catch (e) {
      setActionError(e.message);
    }
  }

  return (
    <div className="stack" style={{ maxWidth: 800, gap: 16 }}>
      <section className="panel">
        {editing ? (
          <EditDetails profile={profile} onSaved={saved} onCancel={() => setEditing(false)} />
        ) : (
          <div className="stack" style={{ gap: 18 }}>
            <div className="spread" style={{ alignItems: "flex-start", flexWrap: "nowrap" }}>
              <div className="cluster" style={{ gap: 16, flexWrap: "nowrap", minWidth: 0 }}>
                <Avatar user={profile} size={72} />
                <div style={{ minWidth: 0 }}>
                  <h1 style={{ fontSize: "clamp(1.6rem, 3.4vw, 2.2rem)" }}>{profile.name}</h1>
                  <p>{profile.headline || (self ? "Add a headline so people know what you do." : "No headline yet.")}</p>
                  <p className="muted small">
                    {[profile.location, profile.role === "recruiter" ? "Recruiter" : "Candidate"].filter(Boolean).join(", ")}
                  </p>
                </div>
              </div>
              {self && (
                <button className="btn ghost small" onClick={() => setEditing(true)}>
                  Edit profile
                </button>
              )}
            </div>
            {!self && <ConnectionAction profile={profile} onChange={reload} />}
            {profile.about && <p className="prose">{profile.about}</p>}
            <Skills items={profile.skills} />
          </div>
        )}
      </section>

      <Notice kind="error">{actionError}</Notice>

      <section className="panel" aria-label="Experience">
        <div className="spread">
          <h2 style={{ fontSize: "1.3rem" }}>Experience</h2>
          {self && adding !== "experience" && (
            <button className="btn ghost small" onClick={() => setAdding("experience")}>
              Add experience
            </button>
          )}
        </div>
        {adding === "experience" && (
          <AddForm
            initial={blankExperience}
            submitLabel="Save experience"
            fields={[
              { key: "title", label: "Title", required: true },
              { key: "company", label: "Company", required: true },
              { key: "start", label: "Start", hint: "e.g. 2022" },
              { key: "end", label: "End", hint: "Leave blank if current" },
              { key: "description", label: "What you did", wide: true, area: true },
            ]}
            onSubmit={async (form) => saved(await api.post("/users/me/experience", { ...form, end: form.end || null }))}
            onCancel={() => setAdding(null)}
          />
        )}
        {profile.experiences.length === 0 && adding !== "experience" && (
          <Empty title="No experience listed">{self ? "Add your roles so recruiters see what you've done." : "This person hasn't added any yet."}</Empty>
        )}
        <ul className="timeline">
          {profile.experiences.map((e) => (
            <li key={e.id}>
              <div className="spread" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
                <div>
                  <strong>{e.title}</strong>
                  <div className="muted">{e.company}</div>
                  <div className="muted small">
                    {[e.start, e.end || "Present"].filter(Boolean).join(" to ")}
                  </div>
                </div>
                {self && (
                  <button className="btn quiet small" aria-label={`Remove ${e.title}`} onClick={() => removeItem("experience", e.id)}>
                    Remove
                  </button>
                )}
              </div>
              {e.description && <p className="prose" style={{ marginTop: 8 }}>{e.description}</p>}
            </li>
          ))}
        </ul>
      </section>

      <section className="panel" aria-label="Education">
        <div className="spread">
          <h2 style={{ fontSize: "1.3rem" }}>Education</h2>
          {self && adding !== "education" && (
            <button className="btn ghost small" onClick={() => setAdding("education")}>
              Add education
            </button>
          )}
        </div>
        {adding === "education" && (
          <AddForm
            initial={blankEducation}
            submitLabel="Save education"
            fields={[
              { key: "school", label: "School", required: true, wide: true },
              { key: "degree", label: "Degree" },
              { key: "year", label: "Year" },
            ]}
            onSubmit={async (form) => saved(await api.post("/users/me/education", form))}
            onCancel={() => setAdding(null)}
          />
        )}
        {profile.educations.length === 0 && adding !== "education" && (
          <Empty title="No education listed">{self ? "Add your school or course." : "This person hasn't added any yet."}</Empty>
        )}
        <ul className="timeline">
          {profile.educations.map((e) => (
            <li key={e.id}>
              <div className="spread" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
                <div>
                  <strong>{e.school}</strong>
                  <div className="muted">{[e.degree, e.year].filter(Boolean).join(", ")}</div>
                </div>
                {self && (
                  <button className="btn quiet small" aria-label={`Remove ${e.school}`} onClick={() => removeItem("education", e.id)}>
                    Remove
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
