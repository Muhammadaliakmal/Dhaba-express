"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, messageOf } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      await api.register({ username, email, password });
      router.replace("/login");
    } catch (err: unknown) {
      setError(messageOf(err, "Registration failed"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="auth-page flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-8">
      <div className="auth-card w-full max-w-md rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm sm:p-8">
        <p className="mb-2 text-center text-xs font-bold uppercase tracking-[0.18em] text-amber-800">A seat at our table</p>
        <h1 className="mb-2 text-center text-3xl font-bold tracking-tight">Create your account</h1>
        <p className="mb-7 text-center text-sm text-zinc-600">Save time when you order and keep up with your meals.</p>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="register-username" className="block text-sm font-medium text-zinc-700">Username</label>
            <input
              id="register-username"
              type="text"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="mt-1 block w-full px-3 py-2 border border-zinc-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              required
            />
          </div>
          <div>
            <label htmlFor="register-email" className="block text-sm font-medium text-zinc-700">Email</label>
            <input
              id="register-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 block w-full px-3 py-2 border border-zinc-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              required
            />
          </div>
          <div>
            <label htmlFor="register-password" className="block text-sm font-medium text-zinc-700">Password</label>
            <input
              id="register-password"
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 block w-full px-3 py-2 border border-zinc-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              required
              minLength={8}
            />
            <p className="text-xs text-zinc-500 mt-1">
              Password must be at least 8 characters
            </p>
          </div>
          {error && (
            <div role="alert" className="text-sm">{error}</div>
          )}
          <button
            type="submit"
            disabled={loading}
          className="w-full rounded-lg bg-blue-600 px-4 py-3 font-semibold text-white disabled:opacity-50"
          >
            {loading ? "Creating account..." : "Create Account"}
          </button>
        </form>
        <p className="mt-6 border-t border-zinc-100 pt-5 text-center text-sm text-zinc-600">
          Already have an account?{" "}
          <Link href="/login" className="text-blue-600 hover:text-blue-500 font-medium">
            Sign in
          </Link>
        </p>
      </div>
    </main>
  );
}
