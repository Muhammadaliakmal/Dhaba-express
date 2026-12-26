"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { messageOf } from "@/lib/api";

export const inputClass = "w-full rounded border border-zinc-300 px-2 py-1";
export const buttonClass = "rounded bg-blue-700 px-3 py-2 text-sm font-medium text-white disabled:opacity-50";
export const boxClass = "rounded-lg border border-zinc-200 bg-white p-4";

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="grid gap-1 text-sm">{label}{children}</label>;
}

export function formValues(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  return new FormData(event.currentTarget);
}

export function usePanel<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    load().then((result) => { if (active) setData(result); })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load this section.")); });
    return () => { active = false; };
  }, [load]);

  async function run(action: () => Promise<unknown>, success = "Saved.") {
    setBusy(true);
    setError("");
    setFeedback("");
    try {
      await action();
      setData(await load());
      if (success) setFeedback(success);
      return true;
    } catch (err: unknown) {
      setError(messageOf(err, "The operation failed."));
      return false;
    } finally {
      setBusy(false);
    }
  }

  return { data, error, feedback, busy, run };
}

export function Feedback({ error, feedback, loading }: { error: string; feedback: string; loading?: boolean }) {
  return <>
    {error && <p role="alert" className="text-red-700">{error}</p>}
    {feedback && <p role="status" className="text-green-800">{feedback}</p>}
    {loading && !error && <p role="status">Loading…</p>}
  </>;
}
