import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { Brand } from "../components/Layout.jsx";
import Meter from "../components/Meter.jsx";
import { Field, Notice } from "../components/ui.jsx";

function SampleScorecard() {
  const rows = [
    ["Correctness", 8],
    ["Depth", 7],
    ["Originality", 6],
  ];
  return (
    <div className="sample" aria-label="Example of a scored answer">
      <strong>How would you debug a slow SQL query in production?</strong>
      <q>"I'd start with EXPLAIN ANALYZE, check for missing indexes, then look at lock waits…"</q>
      <div className="stack">
        {rows.map(([label, value]) => (
          <div className="score-line" key={label}>
            <span className="small">{label}</span>
            <Meter value={value} animate label={label} />
            <span className="value">{value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Auth() {
  const { signIn, signUp } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState("signin");
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "candidate" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  const signingUp = mode === "signup";

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (signingUp) await signUp(form);
      else await signIn(form.email, form.password);
      navigate("/jobs", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth">
      <section className="auth-hero">
        <Brand to="/login" />
        <div className="stack" style={{ gap: 16 }}>
          <h1>Hire on evidence, not résumés.</h1>
          <p>
            Candidates answer questions written for the role. Shortlist scores every answer and ranks
            applicants, so recruiters start with the strongest.
          </p>
        </div>
        <SampleScorecard />
      </section>

      <section className="auth-form">
        <form className="stack" onSubmit={submit} noValidate>
          <h2>{signingUp ? "Create your account" : "Welcome back"}</h2>

          <div className="seg" role="group" aria-label="Sign in or create account">
            <button type="button" aria-pressed={!signingUp} onClick={() => setMode("signin")}>
              Sign in
            </button>
            <button type="button" aria-pressed={signingUp} onClick={() => setMode("signup")}>
              Create account
            </button>
          </div>

          {signingUp && (
            <>
              <Field label="Full name">
                <input type="text" value={form.name} onChange={set("name")} autoComplete="name" required />
              </Field>
              <div className="field">
                <span>I am</span>
                <div className="seg" role="group" aria-label="Account type">
                  <button type="button" aria-pressed={form.role === "candidate"} onClick={() => setForm({ ...form, role: "candidate" })}>
                    Looking for work
                  </button>
                  <button type="button" aria-pressed={form.role === "recruiter"} onClick={() => setForm({ ...form, role: "recruiter" })}>
                    Hiring
                  </button>
                </div>
              </div>
            </>
          )}

          <Field label="Email">
            <input type="email" value={form.email} onChange={set("email")} autoComplete="email" required />
          </Field>
          <Field label="Password" hint={signingUp ? "At least 8 characters" : ""}>
            <input
              type="password"
              value={form.password}
              onChange={set("password")}
              autoComplete={signingUp ? "new-password" : "current-password"}
              required
            />
          </Field>

          <Notice kind="error">{error}</Notice>

          <button className="btn block" disabled={busy}>
            {busy ? "One moment…" : signingUp ? "Create account" : "Sign in"}
          </button>

          <p className="muted small">
            Loaded the demo data? Sign in as maya@demo.dev (candidate) or recruiter@demo.dev with the
            password password123.
          </p>
        </form>
      </section>
    </div>
  );
}
