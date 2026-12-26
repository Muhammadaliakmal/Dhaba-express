"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, messageOf, type PublicReview } from "@/lib/api";

export default function ReviewsPage() {
  const [reviews, setReviews] = useState<PublicReview[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    api.publicReviews().then((result) => { if (active) setReviews(result); })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load reviews.")); });
    return () => { active = false; };
  }, []);
  return <main className="mx-auto max-w-3xl space-y-4 p-5">
    <Link href="/" className="text-blue-700">Back to menu</Link>
    <h1 className="text-3xl font-bold">Verified customer reviews</h1>
    {error && <p role="alert" className="text-red-700">{error}</p>}
    {!reviews && !error && <p role="status">Loading reviews…</p>}
    {reviews?.length === 0 && <p>No published reviews yet.</p>}
    <ul className="space-y-2">{reviews?.map((review, index) => <li key={index} className="space-y-2 rounded border bg-white p-4">
      <p className="font-semibold">{review.rating}/5</p>
      {review.comment && <p className="whitespace-pre-wrap break-words">{review.comment}</p>}
      <p className="text-sm text-zinc-600">{new Date(review.created_at).toLocaleDateString()}</p>
    </li>)}</ul>
  </main>;
}
