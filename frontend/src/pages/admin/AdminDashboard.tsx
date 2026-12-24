import { useState, type FormEvent } from "react";
import { Badge, ErrorBox, Stat } from "../../components/Notices";
import PredictionTable from "../../components/PredictionTable";
import { api, ApiError, formatDate } from "../../lib/api";
import { useApi } from "../../lib/useApi";
import type { AdminStats, ModelVersion, PredictionSummary, Role, User } from "../../lib/types";
import { useAuth } from "../../auth/AuthContext";

type Tab = "users" | "predictions" | "models";

export default function AdminDashboard() {
  const [tab, setTab] = useState<Tab>("users");
  const stats = useApi<AdminStats>("/api/admin/stats");
  const s = stats.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Admin dashboard</h1>
        <p className="text-sm text-slate-500">Manage accounts and monitor analyses.</p>
      </div>
      <ErrorBox>{stats.error}</ErrorBox>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Users (active / total)" value={s ? `${s.active_users} / ${s.total_users}` : "–"} />
        <Stat label="Analyses" value={s?.total_predictions ?? "–"} />
        <Stat label="Analyses, last 7 days" value={s?.predictions_last_7_days ?? "–"} />
        <Stat label="Awaiting review" value={s?.pending_reviews ?? "–"} />
      </div>
      {s && (
        <p className="text-sm text-slate-600">
          {s.users_by_role.user} users · {s.users_by_role.radiologist} radiologists · {s.users_by_role.admin}{" "}
          admins
        </p>
      )}

      <div className="flex gap-2 border-b border-slate-200">
        {(["users", "predictions", "models"] as Tab[]).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium capitalize ${tab === t ? "border-teal-700 text-teal-800" : "border-transparent text-slate-500 hover:text-slate-800"}`}
          >
            {t === "models" ? "Model info" : t}
          </button>
        ))}
      </div>
      {tab === "users" && <UsersPanel onChange={stats.reload} />}
      {tab === "predictions" && <PredictionsPanel />}
      {tab === "models" && <ModelsPanel />}
    </div>
  );
}

function UsersPanel({ onChange }: { onChange: () => void }) {
  const { user: me } = useAuth();
  const [role, setRole] = useState<"" | Role>("");
  const users = useApi<User[]>(`/api/admin/users${role ? `?role=${role}` : ""}`);
  const [error, setError] = useState("");

  async function toggle(u: User) {
    setError("");
    try {
      await api.patch(`/api/admin/users/${u.id}/status`, { is_active: !u.is_active });
      await users.reload();
      onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update the account.");
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="card lg:col-span-2">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-semibold">Accounts</h2>
          <select
            className="input w-auto"
            value={role}
            onChange={(e) => setRole(e.target.value as Role | "")}
          >
            <option value="">All roles</option>
            <option value="user">Users</option>
            <option value="radiologist">Radiologists</option>
            <option value="admin">Admins</option>
          </select>
        </div>
        <ErrorBox>{users.error || error}</ErrorBox>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead>
              <tr>
                <th className="table-th">Name</th>
                <th className="table-th">Role</th>
                <th className="table-th">Last login</th>
                <th className="table-th">Status</th>
                <th className="table-th" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(users.data ?? []).map((u) => (
                <tr key={u.id}>
                  <td className="table-td">
                    <div className="font-medium">{u.full_name}</div>
                    <div className="text-xs text-slate-500">{u.email}</div>
                  </td>
                  <td className="table-td capitalize">{u.role}</td>
                  <td className="table-td whitespace-nowrap text-slate-600">{formatDate(u.last_login_at)}</td>
                  <td className="table-td">
                    {u.is_active ? <Badge tone="teal">Active</Badge> : <Badge tone="red">Inactive</Badge>}
                  </td>
                  <td className="table-td text-right">
                    {u.id !== me?.id && (
                      <button
                        className={u.is_active ? "btn-danger" : "btn-secondary"}
                        onClick={() => toggle(u)}
                      >
                        {u.is_active ? "Deactivate" : "Activate"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <CreateUserForm
        onCreated={() => {
          void users.reload();
          onChange();
        }}
      />
    </div>
  );
}

function CreateUserForm({ onCreated }: { onCreated: () => void }) {
  const blank = { full_name: "", email: "", password: "", role: "radiologist" as Role };
  const [form, setForm] = useState(blank);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      await api.post("/api/admin/users", form);
      setMsg(`Created ${form.role} account for ${form.email}.`);
      setForm(blank);
      onCreated();
    } catch (err) {
      if (err instanceof ApiError)
        setError(err.fieldErrors[0]?.message.replace(/^Value error, /, "") ?? err.message);
    }
  }

  return (
    <form onSubmit={submit} className="card space-y-3">
      <h2 className="text-lg font-semibold">Add an account</h2>
      <p className="text-xs text-slate-500">Use this to create radiologist and admin accounts.</p>
      <ErrorBox>{error}</ErrorBox>
      {msg && <p className="text-sm text-teal-700">{msg}</p>}
      <input
        className="input"
        placeholder="Full name"
        required
        minLength={2}
        value={form.full_name}
        onChange={(e) => setForm({ ...form, full_name: e.target.value })}
      />
      <input
        className="input"
        type="email"
        placeholder="Email"
        required
        value={form.email}
        onChange={(e) => setForm({ ...form, email: e.target.value })}
      />
      <input
        className="input"
        type="password"
        placeholder="Temporary password"
        required
        minLength={8}
        autoComplete="new-password"
        value={form.password}
        onChange={(e) => setForm({ ...form, password: e.target.value })}
      />
      <select
        className="input"
        value={form.role}
        onChange={(e) => setForm({ ...form, role: e.target.value as Role })}
      >
        <option value="radiologist">Radiologist</option>
        <option value="admin">Admin</option>
        <option value="user">User</option>
      </select>
      <button className="btn-primary w-full">Create account</button>
    </form>
  );
}

function PredictionsPanel() {
  const { data, error, loading } = useApi<PredictionSummary[]>("/api/admin/predictions");
  return (
    <div className="card">
      <h2 className="mb-3 text-lg font-semibold">All analyses</h2>
      <ErrorBox>{error}</ErrorBox>
      {loading ? (
        <p className="text-sm text-slate-500">Loading…</p>
      ) : (
        <PredictionTable rows={data ?? []} showUser linkTo={(p) => `/predictions/${p.id}`} />
      )}
    </div>
  );
}

function ModelsPanel() {
  const { data, error } = useApi<ModelVersion[]>("/api/admin/models");
  return (
    <div className="card">
      <h2 className="mb-3 text-lg font-semibold">Model versions</h2>
      <ErrorBox>{error}</ErrorBox>
      {(data ?? []).length === 0 && (
        <p className="text-sm text-slate-500">No model has produced a prediction yet.</p>
      )}
      <ul className="divide-y divide-slate-100">
        {(data ?? []).map((m) => (
          <li key={m.id} className="py-3 text-sm">
            <span className="font-medium">{m.name}</span> {m.version}{" "}
            {m.is_stub && <Badge tone="amber">placeholder</Badge>}
            <div className="text-slate-500">Architecture: {m.architecture ?? "–"}</div>
            <Metrics raw={m.evaluation_metrics} />
          </li>
        ))}
      </ul>
    </div>
  );
}

function Metrics({ raw }: { raw: string | null }) {
  if (!raw) return <div className="text-slate-500">No test-set results recorded yet.</div>;
  let m: Record<string, unknown>;
  try {
    m = JSON.parse(raw);
  } catch {
    return <div className="text-slate-500">Evaluation: {raw}</div>;
  }
  const pct = (v: unknown) => (typeof v === "number" ? `${(v * 100).toFixed(1)}%` : "–");
  const num = (v: unknown) => (typeof v === "number" ? v.toFixed(3) : "–");
  return (
    <div className="mt-1 grid grid-cols-2 gap-x-4 text-slate-600 sm:grid-cols-4">
      <span>Test images: {String(m.n_samples ?? "–")}</span>
      <span>Accuracy: {pct(m.accuracy)}</span>
      <span>Kappa (QWK): {num(m.quadratic_weighted_kappa)}</span>
      <span>Macro F1: {num(m.macro_f1)}</span>
    </div>
  );
}
