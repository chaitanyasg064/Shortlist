import { Link, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout.jsx";
import { Empty } from "./components/ui.jsx";
import { useAuth } from "./auth.jsx";
import Auth from "./pages/Auth.jsx";
import Jobs from "./pages/Jobs.jsx";
import Applications from "./pages/Applications.jsx";
import ApplicationPage from "./pages/ApplicationPage.jsx";
import MyJobs from "./pages/MyJobs.jsx";
import Applicants from "./pages/Applicants.jsx";
import PostJob from "./pages/PostJob.jsx";
import Network from "./pages/Network.jsx";
import Profile from "./pages/Profile.jsx";

function NotFound() {
  return (
    <Empty
      title="Page not found"
      action={
        <Link className="btn" to="/jobs">
          Go to jobs
        </Link>
      }
    >
      That address doesn't match anything here.
    </Empty>
  );
}

/** Only recruiters see these pages; candidates are sent back to the jobs board. */
function RecruiterOnly({ children }) {
  const { user } = useAuth();
  return user?.role === "recruiter" ? children : <Navigate to="/jobs" replace />;
}

function CandidateOnly({ children }) {
  const { user } = useAuth();
  return user?.role === "candidate" ? children : <Navigate to="/jobs" replace />;
}

export default function App() {
  const { user, ready } = useAuth();

  return (
    <Routes>
      <Route path="/login" element={ready && user ? <Navigate to="/jobs" replace /> : <Auth />} />
      <Route element={<Layout />}>
        <Route path="/" element={<Navigate to="/jobs" replace />} />
        <Route path="/jobs" element={<Jobs />} />
        <Route path="/jobs/:id" element={<Jobs />} />
        <Route path="/applications" element={<CandidateOnly><Applications /></CandidateOnly>} />
        <Route path="/applications/:id" element={<ApplicationPage />} />
        <Route path="/my-jobs" element={<RecruiterOnly><MyJobs /></RecruiterOnly>} />
        <Route path="/my-jobs/:id" element={<RecruiterOnly><Applicants /></RecruiterOnly>} />
        <Route path="/post" element={<RecruiterOnly><PostJob /></RecruiterOnly>} />
        <Route path="/network" element={<Network />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/in/:id" element={<Profile />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
