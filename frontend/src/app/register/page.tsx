"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { api, messageOf } from "@/lib/api";
import { AuthShell } from "@/components/auth-shell";
import { Alert, LoadingBlock, Notice } from "@/components/ui";

function safeNext(value: string | null) {
  return value && value.startsWith("/") && !value.startsWith("//") ? value : null;
}

function RegisterForm() {
  const router = useRouter();
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const usernameTooShort = username.length > 0 && username.trim().length < 3;
  const passwordTooShort = password.length > 0 && password.length < 8;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (username.trim().length < 3) {
      setError("Username must be at least 3 characters.");
      return;
    }
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      await api.register({ username: username.trim(), email: email.trim(), password });
      const query = new URLSearchParams({ registered: "1" });
      if (next) query.set("next", next);
      router.replace(`/login?${query.toString()}`);
    } catch (err: unknown) {
      setError(messageOf(err, "Registration failed. Please try again."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell
      eyebrow="A seat at our table"
      title="Create your account"
      subtitle="Save time when you order and keep up with every meal from stove to handover."
    >
      <Notice tone="amber">Your account is for ordering. Staff accounts are created by an administrator.</Notice>
      <form onSubmit={handleSubmit} className="mt-4">
        <div>
          <label className="label" htmlFor="register-username">Username</label>
          <input
            id="register-username"
            name="username"
            type="text"
            autoComplete="username"
            autoFocus
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            required
            minLength={3}
            maxLength={50}
            className="mt-1"
          />
          <p className={`field-hint mt-1${usernameTooShort ? " text-danger" : ""}`}>
            3–50 characters — this is what you sign in with.
          </p>
        </div>
        <div>
          <label className="label" htmlFor="register-email">Email</label>
          <input
            id="register-email"
            name="email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            maxLength={100}
            className="mt-1"
          />
        </div>
        <div>
          <label className="label" htmlFor="register-password">Password</label>
          <div className="password-wrap mt-1">
            <input
              id="register-password"
              name="password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              minLength={8}
              maxLength={128}
            />
            <button
              type="button"
              className="password-toggle"
              aria-pressed={showPassword}
              aria-label={showPassword ? "Hide password" : "Show password"}
              onClick={() => setShowPassword((value) => !value)}
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
          <p className={`field-hint mt-1${passwordTooShort ? " text-danger" : ""}`}>
            At least 8 characters{password.length >= 8 ? " ✓" : "."}
          </p>
        </div>
        {error && <Alert>{error}</Alert>}
        <button type="submit" className="btn btn-primary btn-lg btn-block" disabled={loading}>
          {loading ? <><span className="spinner" aria-hidden="true" /> Creating account…</> : "Create account"}
        </button>
      </form>
      <p className="auth-foot">
        Already have an account?{" "}
        <Link className="link" href={next ? `/login?next=${encodeURIComponent(next)}` : "/login"}>Sign in</Link>
      </p>
    </AuthShell>
  );
}

export default function RegisterPage() {
  return (
    <Suspense fallback={<main className="auth-page"><LoadingBlock label="Loading registration…" /></main>}>
      <RegisterForm />
    </Suspense>
  );
}
