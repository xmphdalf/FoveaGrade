import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";
import { ErrorBox } from "../../components/Notices";
import PredictionView from "../../components/PredictionView";
import { api, ApiError } from "../../lib/api";
import { useApi } from "../../lib/useApi";
import { DR_CLASSES, type PredictionDetail } from "../../lib/types";

export default function ReviewPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { data, error, loading, reload } = useApi<PredictionDetail>(`/api/predictions/${id}`);
  const mine = data?.reviews.find((r) => r.reviewer_id === user?.id);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Review analysis #{id}</h1>
        <Link to="/radiologist" className="btn-secondary">
          Back to queue
        </Link>
      </div>
      <ErrorBox>{error}</ErrorBox>
      {loading && <p className="text-sm text-slate-500">Loading...</p>}
      {data && (
        <div className="grid gap-6 xl:grid-cols-3">
          <div className="xl:col-span-2">
            <PredictionView p={data} />
          </div>
          <div>
            {mine ? (
              <div className="card text-sm text-slate-600">
                You submitted your assessment for this analysis.
              </div>
            ) : (
              <ReviewForm prediction={data} onDone={reload} />
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function ReviewForm({ prediction, onDone }: { prediction: PredictionDetail; onDone: () => void }) {
  const [quality, setQuality] = useState<"acceptable" | "poor" | "ungradable">("acceptable");
  const [agrees, setAgrees] = useState<"" | "yes" | "no">("");
  const [finalClass, setFinalClass] = useState<string>(prediction.predicted_class?.toString() ?? "");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const gradable = quality !== "ungradable";

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post("/api/radiologist/reviews", {
        prediction_id: prediction.id,
        image_quality: quality,
        agrees_with_ai: gradable && agrees ? agrees === "yes" : null,
        final_class: gradable && finalClass !== "" ? Number(finalClass) : null,
        notes: notes || null,
      });
      onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not submit the review.");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="card sticky top-4 space-y-4">
      <h2 className="text-lg font-semibold">Your assessment</h2>
      <ErrorBox>{error}</ErrorBox>
      <fieldset>
        <legend className="label">1. Image quality</legend>
        {(["acceptable", "poor", "ungradable"] as const).map((q) => (
          <label key={q} className="mr-4 inline-flex items-center gap-1 text-sm capitalize">
            <input type="radio" name="quality" checked={quality === q} onChange={() => setQuality(q)} /> {q}
          </label>
        ))}
      </fieldset>
      {gradable && (
        <>
          <fieldset>
            <legend className="label">2. Do you agree with the AI result?</legend>
            {(["yes", "no"] as const).map((v) => (
              <label key={v} className="mr-4 inline-flex items-center gap-1 text-sm capitalize">
                <input
                  type="radio"
                  name="agrees"
                  checked={agrees === v}
                  onChange={() => setAgrees(v)}
                  required
                />{" "}
                {v}
              </label>
            ))}
          </fieldset>
          <div>
            <label className="label" htmlFor="final">
              3. Final severity grade
            </label>
            <select
              id="final"
              className="input"
              value={finalClass}
              onChange={(e) => setFinalClass(e.target.value)}
              required
            >
              <option value="" disabled>
                Choose a grade
              </option>
              {DR_CLASSES.map((c, i) => (
                <option key={c} value={i}>
                  {c}
                </option>
              ))}
            </select>
          </div>
        </>
      )}
      <div>
        <label className="label" htmlFor="notes">
          Notes
        </label>
        <textarea
          id="notes"
          rows={4}
          className="input"
          maxLength={2000}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </div>
      <button className="btn-primary w-full" disabled={busy}>
        {busy ? "Submitting..." : "Submit assessment"}
      </button>
    </form>
  );
}
