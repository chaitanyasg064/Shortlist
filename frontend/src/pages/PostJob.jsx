import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { Field, Notice, SkillsInput } from "../components/ui.jsx";

export default function PostJob() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: "",
    company: "",
    location: "",
    description: "",
    skills: [],
    num_questions: 3,
    difficulty: "medium",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const job = await api.post("/jobs", { ...form, num_questions: Number(form.num_questions) });
      navigate(`/my-jobs/${job.id}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Post a job</h1>
          <p className="muted">Candidates who apply answer AI-written questions based on the title and skills.</p>
        </div>
      </div>

      <form className="panel stack" style={{ gap: 20, maxWidth: 760 }} onSubmit={submit}>
        <div className="form-grid">
          <Field label="Job title">
            <input type="text" value={form.title} onChange={set("title")} required />
          </Field>
          <Field label="Company">
            <input type="text" value={form.company} onChange={set("company")} required />
          </Field>
          <Field label="Location" className="wide">
            <input type="text" value={form.location} onChange={set("location")} placeholder="City, or Remote" />
          </Field>
          <Field label="Description" className="wide">
            <textarea rows={6} value={form.description} onChange={set("description")} required />
          </Field>
          <div className="field wide">
            <span>
              Skills <span className="hint">Used to write the screening questions</span>
            </span>
            <SkillsInput value={form.skills} onChange={(skills) => setForm({ ...form, skills })} />
          </div>
          <Field label="Number of questions">
            <select value={form.num_questions} onChange={set("num_questions")}>
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Difficulty">
            <select value={form.difficulty} onChange={set("difficulty")}>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
          </Field>
        </div>

        <Notice kind="error">{error}</Notice>
        <div>
          <button className="btn" disabled={busy}>
            {busy ? "Posting…" : "Post job"}
          </button>
        </div>
      </form>
    </>
  );
}
