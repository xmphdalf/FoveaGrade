/** Small fetch wrapper: adds the JWT, parses JSON and turns API errors into readable messages. */
const BASE = import.meta.env.VITE_API_BASE_URL ?? "";
const TOKEN_KEY = "retinasense.token";

export class ApiError extends Error {
  status: number;
  fieldErrors: { field: string; message: string }[];
  constructor(status: number, message: string, fieldErrors: { field: string; message: string }[] = []) {
    super(message);
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

let onUnauthorized: () => void = () => {};
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn;
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = tokenStore.get();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");

  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Check that the backend is running.");
  }
  if (!res.ok) {
    let message = "Something went wrong. Please try again.";
    let fieldErrors: { field: string; message: string }[] = [];
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
      if (Array.isArray(body.errors)) fieldErrors = body.errors;
    } catch {
      /* non-JSON error body */
    }
    if (res.status === 401 && token) onUnauthorized();
    throw new ApiError(res.status, message, fieldErrors);
  }
  return res;
}

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await request(path, init);
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export const api = {
  get: <T>(path: string) => json<T>(path),
  post: <T>(path: string, body?: unknown) =>
    json<T>(path, { method: "POST", body: body instanceof FormData ? body : JSON.stringify(body ?? {}) }),
  put: <T>(path: string, body: unknown) => json<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  patch: <T>(path: string, body: unknown) => json<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
  /** Fetch a protected file (image) and return an object URL for <img src>. */
  blobUrl: async (path: string) => URL.createObjectURL(await (await request(path)).blob()),
};

export const formatPercent = (p: number | null | undefined) => (p == null ? "-" : `${(p * 100).toFixed(1)}%`);

export const formatDate = (iso: string | null | undefined) =>
  iso ? new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "-";
