import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ErrorBox } from "../components/Notices";
import { api, ApiError } from "../lib/api";
import { AuthShell } from "./LoginPage";

export default function RegisterPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", phone: "", password: "", confirm: "" });
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [k]: e.target.value });

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setFieldErrors({});
    if (form.password !== form.confirm) {
      setFieldErrors({ confirm: "Passwords do not match." });
      return;
    }
    setBusy(true);
    try {
      await api.post("/api/auth/register", {
        full_name: form.full_name,
        email: form.email,
        phone: form.phone || null,
        password: form.password,
      });
      await login(form.email, form.password);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
        setFieldErrors(
          Object.fromEntries(err.fieldErrors.map((f) => [f.field, f.message.replace(/^Value error, /, "")])),
        );
      } else setError("Registration failed.");
    } finally {
      setBusy(false);
    }
  }

  const field = (
    key: keyof typeof form,
    label: string,
    type = "text",
    extra: Record<string, unknown> = {},
  ) => (
    <div>
      <label className="label" htmlFor={key}>
        {label}
      </label>
      <input id={key} type={type} className="input" value={form[key]} onChange={set(key)} {...extra} />
      {fieldErrors[key] && <p className="mt-1 text-xs text-red-700">{fieldErrors[key]}</p>}
    </div>
  );

  return (
    <AuthShell title="Create an account" subtitle="Register to upload retinal images and view AI results.">
      <form onSubmit={onSubmit} className="space-y-4">
        <ErrorBox>{error}</ErrorBox>
        {field("full_name", "Full name", "text", { required: true, minLength: 2, autoComplete: "name" })}
        {field("email", "Email", "email", { required: true, autoComplete: "email" })}
        {field("phone", "Phone (optional)", "tel", { autoComplete: "tel" })}
        {field("password", "Password", "password", {
          required: true,
          minLength: 8,
          autoComplete: "new-password",
        })}
        <p className="-mt-2 text-xs text-slate-500">At least 8 characters, with a letter and a number.</p>
        {field("confirm", "Confirm password", "password", { required: true, autoComplete: "new-password" })}
        <button className="btn-primary w-full" disabled={busy}>
          {busy ? "Creating account..." : "Register"}
        </button>
        <p className="text-center text-sm text-slate-600">
          Already registered?{" "}
          <Link to="/login" className="font-medium text-teal-700 hover:underline">
            Log in
          </Link>
        </p>
      </form>
    </AuthShell>
  );
}
