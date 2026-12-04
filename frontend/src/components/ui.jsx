import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

/** Load data on mount / when deps change. Keeps the previous data while reloading. */
export function useLoad(loader, deps = []) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let alive = true;
    setState((s) => ({ ...s, loading: true, error: null }));
    loader()
      .then((data) => alive && setState({ data, error: null, loading: false }))
      .catch((e) => alive && setState({ data: null, error: e.message, loading: false }));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return {
    ...state,
    reload: () => setTick((t) => t + 1),
    setData: (next) =>
      setState((s) => ({ ...s, data: typeof next === "function" ? next(s.data) : next })),
  };
}

const AVATAR_COLORS = ["#2d43d6", "#0f766e", "#7c3aed", "#b45309", "#be185d", "#15803d"];

export function Avatar({ user, size = 40 }) {
  const name = user?.name || "?";
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0].toUpperCase())
    .join("");
  const color = AVATAR_COLORS[(user?.id || 0) % AVATAR_COLORS.length];
  return (
    <span
      className="avatar"
      aria-hidden="true"
      style={{ width: size, height: size, background: color, fontSize: size * 0.4 }}
    >
      {initials}
    </span>
  );
}

export function Notice({ kind = "", children }) {
  if (!children) return null;
  return (
    <div className={`notice ${kind}`} role={kind === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}

export function Loading({ children = "Loading…" }) {
  return (
    <p className="loading" role="status">
      {children}
    </p>
  );
}

export function Empty({ title, children, action }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}

export function Field({ label, hint, children, className = "" }) {
  return (
    <label className={`field ${className}`}>
      <span>
        {label} {hint && <span className="hint">{hint}</span>}
      </span>
      {children}
    </label>
  );
}

export function Skills({ items = [] }) {
  if (!items.length) return null;
  return (
    <div className="cluster">
      {items.map((s) => (
        <span key={s} className="chip">
          {s}
        </span>
      ))}
    </div>
  );
}

/** Type a skill and press Enter or comma to add it. */
export function SkillsInput({ value, onChange }) {
  const [draft, setDraft] = useState("");

  const add = () => {
    const skill = draft.trim().replace(/,$/, "");
    if (skill && !value.some((s) => s.toLowerCase() === skill.toLowerCase())) {
      onChange([...value, skill]);
    }
    setDraft("");
  };

  return (
    <div className="stack" style={{ gap: 8 }}>
      <input
        type="text"
        value={draft}
        placeholder="Type a skill and press Enter"
        aria-label="Add a skill"
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === ",") {
            e.preventDefault();
            add();
          } else if (e.key === "Backspace" && !draft && value.length) {
            onChange(value.slice(0, -1));
          }
        }}
        onBlur={add}
      />
      {value.length > 0 && (
        <div className="cluster">
          {value.map((s) => (
            <span key={s} className="chip">
              {s}
              <button type="button" aria-label={`Remove ${s}`} onClick={() => onChange(value.filter((x) => x !== s))}>
                ×
              </button>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export function RecBadge({ value }) {
  if (!value) return null;
  const kind = value === "Strong hire" || value === "Hire" ? "good" : value === "Borderline" ? "warn" : "bad";
  return <span className={`badge ${kind}`}>{value}</span>;
}

export function StatusBadge({ application }) {
  if (!application) return null;
  return application.status === "screened" ? (
    <span className="badge accent">Screened</span>
  ) : (
    <span className="badge">In progress</span>
  );
}

export const placeLine = (...parts) => parts.filter(Boolean).join(", ");

export function BackLink({ to, children }) {
  return (
    <Link to={to} className="only-mobile back-link small">
      {children}
    </Link>
  );
}
