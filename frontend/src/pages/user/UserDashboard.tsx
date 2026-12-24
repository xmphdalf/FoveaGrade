import { Link } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";
import { ErrorBox, Stat } from "../../components/Notices";
import PredictionTable from "../../components/PredictionTable";
import { useApi } from "../../lib/useApi";
import type { PredictionSummary } from "../../lib/types";

export default function UserDashboard() {
  const { user } = useAuth();
  const { data, error, loading } = useApi<PredictionSummary[]>("/api/predictions");
  const rows = data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Welcome, {user?.full_name.split(" ")[0]}</h1>
          <p className="text-sm text-slate-500">
            Upload a retinal fundus image to get an AI severity assessment.
          </p>
        </div>
        <Link to="/analyze" className="btn-primary">
          New analysis
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Analyses" value={rows.length} />
        <Stat label="Reviewed by radiologist" value={rows.filter((r) => r.reviewed).length} />
        <Stat label="Awaiting review" value={rows.filter((r) => !r.reviewed).length} />
      </div>

      <div className="card">
        <h2 className="mb-3 text-lg font-semibold">Prediction history</h2>
        <ErrorBox>{error}</ErrorBox>
        {loading ? (
          <p className="text-sm text-slate-500">Loading...</p>
        ) : (
          <PredictionTable rows={rows} linkTo={(p) => `/predictions/${p.id}`} />
        )}
      </div>
    </div>
  );
}
