import { useState, type FormEvent } from "react";
import { useAuth } from "../auth/AuthContext";
import { ErrorBox } from "../components/Notices";
import { api, ApiError, formatDate } from "../lib/api";
import type { User } from "../lib/types";

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [name, setName] = useState(user?.full_name ?? "");
  const [phone, setPhone] = useState(user?.phone ?? "");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [pw, setPw] = useState({ current: "", next: "" });
  const [pwMsg, setPwMsg] = useState("");
  const [pwError, setPwError] = useState("");
  if (!user) return null;

  async function saveProfile(e: FormEvent) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      setUser(await api.put<User>("/api/profile", { full_name: name, phone: phone || null }));
      setMsg("Profile saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save.");
    }
  }

  async function changePassword(e: FormEvent) {
    e.preventDefault();
    setPwMsg("");
    setPwError("");
    try {
      await api.put("/api/profile/password", { current_password: pw.current, new_password: pw.next });
      setPw({ current: "", next: "" });
      setPwMsg("Password changed.");
    } catch (err) {
      if (err instanceof ApiError)
        setPwError(err.fieldErrors[0]?.message.replace(/^Value error, /, "") ?? err.message);
    }
  }

  return (
    <div className="grid gap-6 md:grid-cols-2">
      <form onSubmit={saveProfile} className="card space-y-4">
        <h1 className="text-lg font-semibold">Profile</h1>
        <dl className="grid grid-cols-2 gap-2 text-sm">
          <dt className="text-slate-500">Email</dt>
          <dd>{user.email}</dd>
          <dt className="text-slate-500">Role</dt>
          <dd className="capitalize">{user.role}</dd>
          <dt className="text-slate-500">Member since</dt>
          <dd>{formatDate(user.created_at)}</dd>
        </dl>
        <ErrorBox>{error}</ErrorBox>
        <div>
          <label className="label" htmlFor="name">
            Full name
          </label>
          <input
            id="name"
            className="input"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            minLength={2}
          />
        </div>
        <div>
          <label className="label" htmlFor="phone">
            Phone
          </label>
          <input id="phone" className="input" value={phone} onChange={(e) => setPhone(e.target.value)} />
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-primary">Save</button>
          {msg && <span className="text-sm text-teal-700">{msg}</span>}
        </div>
      </form>

      <form onSubmit={changePassword} className="card space-y-4">
        <h2 className="text-lg font-semibold">Change password</h2>
        <ErrorBox>{pwError}</ErrorBox>
        <div>
          <label className="label" htmlFor="cur">
            Current password
          </label>
          <input
            id="cur"
            type="password"
            className="input"
            value={pw.current}
            onChange={(e) => setPw({ ...pw, current: e.target.value })}
            required
            autoComplete="current-password"
          />
        </div>
        <div>
          <label className="label" htmlFor="new">
            New password
          </label>
          <input
            id="new"
            type="password"
            className="input"
            value={pw.next}
            onChange={(e) => setPw({ ...pw, next: e.target.value })}
            required
            minLength={8}
            autoComplete="new-password"
          />
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-primary">Change password</button>
          {pwMsg && <span className="text-sm text-teal-700">{pwMsg}</span>}
        </div>
      </form>
    </div>
  );
}
