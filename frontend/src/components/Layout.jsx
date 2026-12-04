import { useEffect, useState } from "react";
import { Link, NavLink, Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { Avatar, Loading } from "./ui.jsx";

const THEME_KEY = "shortlist.theme";

function useTheme() {
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem(THEME_KEY) || "";
    } catch {
      return "";
    }
  });
  useEffect(() => {
    if (theme) document.documentElement.dataset.theme = theme;
    else delete document.documentElement.dataset.theme;
    try {
      theme ? localStorage.setItem(THEME_KEY, theme) : localStorage.removeItem(THEME_KEY);
    } catch {
      /* ignore */
    }
  }, [theme]);

  const isDark =
    theme === "dark" || (!theme && window.matchMedia?.("(prefers-color-scheme: dark)").matches);
  return [isDark, () => setTheme(isDark ? "light" : "dark")];
}

export function Brand({ to = "/" }) {
  return (
    <Link to={to} className="brand" aria-label="Shortlist home">
      <svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="7" fill="currentColor" opacity="0.14" />
        <rect x="6" y="19" width="4" height="7" rx="1" fill="currentColor" />
        <rect x="12" y="13" width="4" height="13" rx="1" fill="currentColor" />
        <rect x="18" y="8" width="4" height="18" rx="1" fill="currentColor" />
        <rect x="24" y="15" width="3" height="11" rx="1" fill="currentColor" opacity="0.4" />
      </svg>
      Shortlist
    </Link>
  );
}

export default function Layout() {
  const { user, ready, signOut } = useAuth();
  const [isDark, toggleTheme] = useTheme();

  if (!ready) return <Loading>Loading your account…</Loading>;
  if (!user) return <Navigate to="/login" replace />;

  const recruiter = user.role === "recruiter";
  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <Brand to="/jobs" />
          <nav className="nav" aria-label="Main">
            <NavLink to="/jobs">Jobs</NavLink>
            {recruiter ? (
              <>
                <NavLink to="/my-jobs">My postings</NavLink>
                <NavLink to="/post">Post a job</NavLink>
              </>
            ) : (
              <NavLink to="/applications">My applications</NavLink>
            )}
            <NavLink to="/network">Network</NavLink>
          </nav>
          <div className="me">
            <Link to="/profile" aria-label="Your profile">
              <Avatar user={user} size={32} />
              <span className="name">{user.name}</span>
            </Link>
            <button className="btn quiet small" onClick={toggleTheme}>
              {isDark ? "Light" : "Dark"}
            </button>
            <button className="btn ghost small" onClick={signOut}>
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main className="page">
        <Outlet />
      </main>
    </>
  );
}
