"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { messageOf } from "@/lib/api";
import { Alert, LoadingBlock, Notice } from "@/components/ui";

/** Shared classes for the management panels. Global form styles cover inputs. */
export const inputClass = "";
export const buttonClass = "btn btn-primary btn-sm";
export const boxClass = "panel";

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="label">
      {label}
      {children}
    </label>
  );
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
  if (error) return <div className="mb-4"><Alert>{error}</Alert></div>;
  if (feedback) return <div className="mb-4"><Notice>{feedback}</Notice></div>;
  if (loading) return <LoadingBlock label="Loading…" />;
  return null;
}
