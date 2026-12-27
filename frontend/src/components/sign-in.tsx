"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { api, messageOf } from "@/lib/api";
import { saveSession } from "@/lib/shop";
import { AuthShell } from "@/components/auth-shell";
import { Alert, LoadingBlock, Notice } from "@/components/ui";
import { safeSignInDestination, WORKSPACES, type WorkspaceRole } from "@/lib/workspaces";

function LoginForm({ role }: { role?: WorkspaceRole }) {
  const router = useRouter();
  const params = useSearchParams();
  const registered = params.get("registered") === "1";
  const next = params.get("next");
  const workspace = role ? WORKSPACES[role] : null;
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
      const data = await api.login({ username: username.trim(), password, role });
      saveSession(data);
      router.replace(safeSignInDestination(next, data.user.role));
    } catch (err: unknown) {
      setError(messageOf(err, "Login failed. Check your details and try again."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell
      eyebrow={workspace?.title ?? "Welcome back"}
      title={workspace?.loginTitle ?? "Sign in to your account"}
      subtitle={workspace ? "Use the account issued for this workspace." : "Track orders, reorder your favourites, and pick up right where you left off."}
      workspace={workspace?.title}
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
      {!workspace && <p className="auth-foot">
        New to Dhaba Express?{" "}
        <Link className="link" href={next ? `/register?next=${encodeURIComponent(safeSignInDestination(next, "customer"))}` : "/register"}>Create an account</Link>
      </p>}
      <nav className="operations-sign-in-links" aria-label="Sign-in options">
        {workspace && <Link className="link" href="/login">Customer</Link>}
        {Object.values(WORKSPACES).filter((item) => item !== workspace).map((item) => (
          <Link className="link" href={`${item.root}/login`} key={item.root}>{item.title}</Link>
        ))}
      </nav>
    </AuthShell>
  );
}

export function SignIn({ role }: { role?: WorkspaceRole }) {
  return (
    <Suspense fallback={<main className="auth-page"><LoadingBlock label="Loading sign in…" /></main>}>
      <LoginForm role={role} />
    </Suspense>
  );
}
