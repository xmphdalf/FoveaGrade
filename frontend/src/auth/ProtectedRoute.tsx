import { Navigate, Outlet, useLocation } from "react-router-dom";
import type { Role } from "../lib/types";
import { homeForRole, useAuth } from "./AuthContext";

/** Requires login; with `roles`, also requires one of those roles (FR-06). */
export function ProtectedRoute({ roles }: { roles?: Role[] }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return <div className="p-10 text-center text-slate-500">Loading...</div>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (roles && !roles.includes(user.role)) return <Navigate to={homeForRole(user.role)} replace />;
  return <Outlet />;
}

/** For /login and /register: signed-in users go straight to their dashboard. */
export function GuestOnly() {
  const { user, loading } = useAuth();
  if (loading) return null;
  return user ? <Navigate to={homeForRole(user.role)} replace /> : <Outlet />;
}
