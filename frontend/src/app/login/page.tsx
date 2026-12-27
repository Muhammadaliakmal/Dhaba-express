"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { api, messageOf } from "@/lib/api";
import { saveSession } from "@/lib/shop";
import { AuthShell } from "@/components/auth-shell";
import { Alert, LoadingBlock, Notice } from "@/components/ui";

function safeNext(value: string | null) {
  return value && value.startsWith("/") && !value.startsWith("//") ? value : null;
}

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const registered = params.get("registered") === "1";
  const next = safeNext(params.get("next"));
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!username.trim() || !password) {
      setError("Enter your username and password.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await api.login({ username: username.trim(), password });
      saveSession(data);
      const fallback = data.user.role === "admin" ? "/admin" : data.user.role === "kitchen_staff" ? "/kitchen" : "/";
      router.replace(next ?? fallback);
    } catch (err: unknown) {
      setError(messageOf(err, "Login failed. Check your details and try again."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell
      eyebrow="Welcome back"
      title="Sign in to your account"
      subtitle="Track orders, reorder your favourites, and pick up right where you left off."
    >
      {registered && !error && (
        <div className="mb-4"><Notice>Account created. Sign in to start ordering.</Notice></div>
      )}
      {next && !error && (
        <div className="mb-4"><Notice tone="amber">Sign in to continue to the page you were opening.</Notice></div>
      )}
      <form onSubmit={handleSubmit}>
        <div>
          <label className="label" htmlFor="login-username">Username</label>
          <input
            id="login-username"
            name="username"
            type="text"
            autoComplete="username"
            autoFocus
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            required
            maxLength={50}
            className="mt-1"
          />
        </div>
        <div>
          <label className="label" htmlFor="login-password">Password</label>
          <div className="password-wrap mt-1">
            <input
              id="login-password"
              name="password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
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
        </div>
        {error && <Alert>{error}</Alert>}
        <button type="submit" className="btn btn-primary btn-lg btn-block" disabled={loading}>
          {loading ? <><span className="spinner" aria-hidden="true" /> Signing in…</> : "Sign in"}
        </button>
      </form>
      <p className="auth-foot">
        New to Dhaba Express?{" "}
        <Link className="link" href={next ? `/register?next=${encodeURIComponent(next)}` : "/register"}>Create an account</Link>
      </p>
      <p className="mt-3 text-center text-xs text-muted">Kitchen staff and administrators sign in here too.</p>
    </AuthShell>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<main className="auth-page"><LoadingBlock label="Loading sign in…" /></main>}>
      <LoginForm />
    </Suspense>
  );
}
