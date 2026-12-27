import Link from "next/link";
import { PageHeader } from "@/components/ui";
import { MANAGEMENT_SECTIONS } from "@/lib/workspaces";

export default function Page() {
  return <main className="page-shell page-shell-wide">
    <PageHeader title="Restaurant management" />
    <ul className="operations-directory">
      {MANAGEMENT_SECTIONS.map(([id, label]) => <li key={id}><Link href={`/admin/manage/${id}`}>{label}</Link></li>)}
    </ul>
  </main>;
}
