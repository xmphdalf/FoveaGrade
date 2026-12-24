import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ErrorBox } from "../../components/Notices";
import { api, ApiError } from "../../lib/api";
import type { PredictionDetail } from "../../lib/types";
import { useApi } from "../../lib/useApi";

interface UploadRules {
  max_upload_mb: number;
  allowed_image_types: string[];
}
const FALLBACK: UploadRules = { max_upload_mb: 10, allowed_image_types: ["image/jpeg", "image/png"] };

export default function NewAnalysisPage() {
  const navigate = useNavigate();
  const rules = useApi<UploadRules>("/api/meta/upload").data ?? FALLBACK;
  const MAX_MB = rules.max_upload_mb;
  const TYPES = rules.allowed_image_types;
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview);
    },
    [preview],
  );

  function choose(f: File | undefined) {
    setError("");
    if (!f) return;
    // FR-09: quick client-side checks; the server validates again.
    if (!TYPES.includes(f.type))
      return setError("Unsupported file format. Please choose a JPEG or PNG image.");
    if (f.size > MAX_MB * 1024 * 1024)
      return setError("The uploaded image exceeds the maximum allowed size.");
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  async function analyse() {
    if (!file) return;
    setBusy(true);
    setError("");
    const body = new FormData();
    body.append("file", file);
    try {
      const result = await api.post<PredictionDetail>("/api/predictions", body);
      navigate(`/predictions/${result.id}`);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "The image could not be analyzed at this time. Please try again.",
      );
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">New analysis</h1>
        <p className="text-sm text-slate-500">JPEG or PNG retinal fundus photograph, up to {MAX_MB} MB.</p>
      </div>
      <div className="card space-y-4">
        <ErrorBox>{error}</ErrorBox>
        <div
          className="grid min-h-64 cursor-pointer place-items-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-4 text-center hover:border-teal-500"
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            choose(e.dataTransfer.files[0]);
          }}
        >
          {preview ? (
            <img src={preview} alt="Selected fundus image preview" className="max-h-80 rounded-lg" />
          ) : (
            <div className="text-sm text-slate-500">
              <p className="font-medium text-slate-700">Drop an image here or click to choose</p>
              <p>The image is previewed before you submit it.</p>
            </div>
          )}
        </div>
        <input
          ref={inputRef}
          type="file"
          accept={TYPES.join(",")}
          className="hidden"
          onChange={(e) => choose(e.target.files?.[0])}
        />
        {file && (
          <p className="text-sm text-slate-600">
            {file.name} | {(file.size / 1024).toFixed(0)} KB
          </p>
        )}
        <div className="flex gap-3">
          <button className="btn-primary" disabled={!file || busy} onClick={analyse}>
            {busy ? "Analysing..." : "Start analysis"}
          </button>
          {file && !busy && (
            <button
              className="btn-secondary"
              onClick={() => {
                setFile(null);
                setPreview(null);
              }}
            >
              Clear
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
