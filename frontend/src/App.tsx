import { Navigate, Route, Routes } from "react-router-dom";
import { homeForRole, useAuth } from "./auth/AuthContext";
import { GuestOnly, ProtectedRoute } from "./auth/ProtectedRoute";
import Layout from "./components/Layout";
import AdminDashboard from "./pages/admin/AdminDashboard";
import LoginPage from "./pages/LoginPage";
import ProfilePage from "./pages/ProfilePage";
import RadiologistDashboard from "./pages/radiologist/RadiologistDashboard";
import ReviewPage from "./pages/radiologist/ReviewPage";
import RegisterPage from "./pages/RegisterPage";
import NewAnalysisPage from "./pages/user/NewAnalysisPage";
import PredictionPage from "./pages/user/PredictionPage";
import UserDashboard from "./pages/user/UserDashboard";

function Home() {
  const { user, loading } = useAuth();
  if (loading) return null;
  return <Navigate to={user ? homeForRole(user.role) : "/login"} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route>

      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route path="/profile" element={<ProfilePage />} />
          <Route element={<ProtectedRoute roles={["user", "admin"]} />}>
            <Route path="/predictions/:id" element={<PredictionPage />} />
          </Route>
          <Route element={<ProtectedRoute roles={["user"]} />}>
            <Route path="/dashboard" element={<UserDashboard />} />
            <Route path="/analyze" element={<NewAnalysisPage />} />
          </Route>
          <Route element={<ProtectedRoute roles={["admin"]} />}>
            <Route path="/admin" element={<AdminDashboard />} />
          </Route>
          <Route element={<ProtectedRoute roles={["radiologist"]} />}>
            <Route path="/radiologist" element={<RadiologistDashboard />} />
            <Route path="/radiologist/review/:id" element={<ReviewPage />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Home />} />
    </Routes>
  );
}
