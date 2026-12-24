import { Link, useParams } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";
import { ErrorBox } from "../../components/Notices";
import PredictionView from "../../components/PredictionView";
import { useApi } from "../../lib/useApi";
import type { PredictionDetail } from "../../lib/types";

export default function PredictionPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { data, error, loading } = useApi<PredictionDetail>(`/api/predictions/${id}`);
  const back = user?.role === "admin" ? "/admin" : "/dashboard";

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Analysis #{id}</h1>
        <Link to={back} className="btn-secondary">
          Back
        </Link>
      </div>
      <ErrorBox>{error}</ErrorBox>
      {loading && <p className="text-sm text-slate-500">Loading...</p>}
      {data && <PredictionView p={data} />}
    </div>
  );
}
