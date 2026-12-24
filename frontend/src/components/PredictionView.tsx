import { useState } from "react";
import { formatDate, formatPercent } from "../lib/api";
import type { PredictionDetail } from "../lib/types";
import { Badge, StubBanner } from "./Notices";
import ProbabilityBars from "./ProbabilityBars";
import SecureImage from "./SecureImage";

const QUALITY_LABEL = { acceptable: "Acceptable", poor: "Poor", ungradable: "Ungradable" };

/** Shared result layout: original image beside Grad-CAM, prediction, probabilities, reviews. */
export default function PredictionView({ p }: { p: PredictionDetail }) {
  const gradcam = p.explanations[0];
  const [view, setView] = useState<"overlay" | "heatmap">("overlay");
  const gradcamUrl = view === "overlay" ? gradcam?.overlay_url : gradcam?.heatmap_url;
  return (
    <div className="space-y-6">
      {p.is_stub && <StubBanner />}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card">
          <h3 className="mb-3 text-sm font-semibold text-slate-700">Original image</h3>
          <SecureImage
            src={p.image.url}
            alt="Uploaded retinal fundus image"
            className="aspect-square w-full rounded-lg object-contain bg-black"
          />
          <p className="mt-2 text-xs text-slate-500">
            {p.image.original_filename} | {p.image.width}x{p.image.height}px |{" "}
            {(p.image.size_bytes / 1024).toFixed(0)} KB
          </p>
        </div>
        <div className="card">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-700">Grad-CAM explanation</h3>
            {gradcam && (
              <div className="flex rounded-lg border border-slate-200 p-0.5 text-xs">
                {(["overlay", "heatmap"] as const).map((v) => (
                  <button
                    key={v}
                    type="button"
                    onClick={() => setView(v)}
                    className={`rounded-md px-2 py-1 capitalize ${view === v ? "bg-teal-700 text-white" : "text-slate-600"}`}
                  >
                    {v}
                  </button>
                ))}
              </div>
            )}
          </div>
          {gradcamUrl ? (
            <SecureImage
              src={gradcamUrl}
              alt={`Grad-CAM ${view}`}
              className="aspect-square w-full rounded-lg object-contain bg-black"
            />
          ) : (
            <div className="grid aspect-square w-full place-items-center rounded-lg border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-sm text-slate-500">
              {p.is_stub
                ? "No heatmap for demo output. It appears once the trained model is connected."
                : "No Grad-CAM visualization is available for this analysis."}
            </div>
          )}
          <p className="mt-2 text-xs text-slate-500">
            Red and yellow areas influenced the predicted grade most. This shows where the model looked, not a
            map of lesions.
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card">
          <h3 className="text-sm font-semibold text-slate-700">Predicted severity</h3>
          <p className="mt-2 text-2xl font-semibold text-slate-900">{p.predicted_label ?? "Not available"}</p>
          <p className="text-sm text-slate-600">Confidence {formatPercent(p.confidence)}</p>
          <dl className="mt-4 grid grid-cols-2 gap-1 text-xs text-slate-500">
            <dt>Analysed</dt>
            <dd>{formatDate(p.created_at)}</dd>
            <dt>Model</dt>
            <dd>{p.model_version ? `${p.model_version.name} ${p.model_version.version}` : "-"}</dd>
            <dt>Processing time</dt>
            <dd>{p.inference_ms != null ? `${p.inference_ms.toFixed(0)} ms` : "-"}</dd>
            {p.user_email && (
              <>
                <dt>Uploaded by</dt>
                <dd>{p.user_email}</dd>
              </>
            )}
          </dl>
        </div>
        <div className="card">
          <h3 className="mb-4 text-sm font-semibold text-slate-700">Class probabilities</h3>
          <ProbabilityBars items={p.probabilities} predicted={p.predicted_class} />
        </div>
      </div>

      <div className="card">
        <h3 className="mb-3 text-sm font-semibold text-slate-700">Radiologist review</h3>
        {p.reviews.length === 0 ? (
          <p className="text-sm text-slate-500">Not reviewed yet.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {p.reviews.map((r) => (
              <li key={r.id} className="py-3 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{r.reviewer_name}</span>
                  <Badge tone={r.image_quality === "acceptable" ? "teal" : "amber"}>
                    Image quality: {QUALITY_LABEL[r.image_quality]}
                  </Badge>
                  {r.agrees_with_ai != null && (
                    <Badge tone={r.agrees_with_ai ? "teal" : "red"}>
                      {r.agrees_with_ai ? "Agrees with AI" : "Disagrees with AI"}
                    </Badge>
                  )}
                  <span className="text-xs text-slate-500">{formatDate(r.reviewed_at)}</span>
                </div>
                {r.final_label && (
                  <p className="mt-1">
                    Final assessment: <strong>{r.final_label}</strong>
                  </p>
                )}
                {r.notes && <p className="mt-1 whitespace-pre-line text-slate-600">{r.notes}</p>}
              </li>
            ))}
          </ul>
        )}
      </div>

      <p className="text-xs text-slate-500">{p.disclaimer}</p>
    </div>
  );
}
