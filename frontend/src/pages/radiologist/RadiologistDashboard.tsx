import { useState } from "react";
import { ErrorBox } from "../../components/Notices";
import PredictionTable from "../../components/PredictionTable";
import { useApi } from "../../lib/useApi";
import type { PredictionSummary } from "../../lib/types";

export default function RadiologistDashboard() {
  const [status, setStatus] = useState<"pending" | "reviewed">("pending");
  const { data, error, loading } = useApi<PredictionSummary[]>(`/api/radiologist/reviews?status=${status}`);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Radiologist dashboard</h1>
        <p className="text-sm text-slate-500">
          Verify image quality, review the AI result and Grad-CAM, then submit your assessment.
        </p>
      </div>
      <div className="card">
        <div className="mb-3 flex gap-2">
          <button
            className={status === "pending" ? "btn-primary" : "btn-secondary"}
            onClick={() => setStatus("pending")}
          >
            To review
          </button>
          <button
            className={status === "reviewed" ? "btn-primary" : "btn-secondary"}
            onClick={() => setStatus("reviewed")}
          >
            My reviews
          </button>
        </div>
        <ErrorBox>{error}</ErrorBox>
        {loading ? (
          <p className="text-sm text-slate-500">Loading...</p>
        ) : (
          <PredictionTable
            rows={data ?? []}
            showUser
            linkTo={(p) => `/radiologist/review/${p.id}`}
            empty={
              status === "pending"
                ? "Nothing waiting for your review."
                : "You have not reviewed anything yet."
            }
          />
        )}
      </div>
    </div>
  );
}
