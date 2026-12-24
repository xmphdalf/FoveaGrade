import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import type { Role } from "../lib/types";

const NAV: Record<Role, { to: string; label: string }[]> = {
  user: [
    { to: "/dashboard", label: "Dashboard" },
    { to: "/analyze", label: "New analysis" },
  ],
  admin: [{ to: "/admin", label: "Admin dashboard" }],
  radiologist: [{ to: "/radiologist", label: "Review queue" }],
};

const ROLE_LABEL: Record<Role, string> = { user: "User", admin: "Admin", radiologist: "Radiologist" };

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  if (!user) return null;

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `rounded-md px-3 py-2 text-sm font-medium ${isActive ? "bg-teal-50 text-teal-800" : "text-slate-600 hover:text-slate-900"}`;

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
          <div className="flex items-center gap-6">
            <span className="flex items-center gap-2 font-semibold text-teal-800">
              <img src="/favicon.svg" alt="" className="h-6 w-6" /> RetinaSense AI
            </span>
            <nav className="flex gap-1">
              {NAV[user.role].map((n) => (
                <NavLink key={n.to} to={n.to} end className={linkClass}>
                  {n.label}
                </NavLink>
              ))}
              <NavLink to="/profile" className={linkClass}>
                Profile
              </NavLink>
            </nav>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <span className="hidden text-slate-600 sm:inline">
              {user.full_name} · <span className="font-medium">{ROLE_LABEL[user.role]}</span>
            </span>
            <button
              className="btn-secondary"
              onClick={async () => {
                await logout();
                navigate("/login");
              }}
            >
              Log out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
      <footer className="mx-auto max-w-6xl px-4 pb-8 text-xs text-slate-400">
        Academic capstone prototype. AI output is decision support only and does not replace professional
        medical diagnosis.
      </footer>
    </div>
  );
}
