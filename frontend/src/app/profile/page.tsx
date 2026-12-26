"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, messageOf, type User } from "@/lib/api";
import { useUser } from "@/lib/shop";

export default function ProfilePage() {
  const user = useUser();
  const [profile, setProfile] = useState<User | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!user?.id) return;
    let active = true;
    api.profile().then((result) => { if (active) setProfile(result); })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load your profile.")); });
    return () => { active = false; };
  }, [user?.id]);
  if (user === undefined) return <p className="p-5">Loading session…</p>;
  if (!user) return <p className="p-5"><Link href="/login">Sign in to view your profile</Link></p>;
  return <main className="mx-auto max-w-xl space-y-4 p-5">
    <Link href="/" className="text-blue-700">Dhaba Express</Link>
    <h1 className="text-3xl font-bold">Your profile</h1>
    {error && <p role="alert" className="text-red-700">{error}</p>}
    {!profile && !error && <p role="status">Loading profile…</p>}
    {profile && <dl className="space-y-3 rounded border bg-white p-4">
      <div><dt className="font-medium">Username</dt><dd>{profile.username}</dd></div>
      <div><dt className="font-medium">Email</dt><dd>{profile.email}</dd></div>
      <div><dt className="font-medium">Account role</dt><dd className="capitalize">{profile.role.replaceAll("_", " ")}</dd></div>
    </dl>}
  </main>;
}
