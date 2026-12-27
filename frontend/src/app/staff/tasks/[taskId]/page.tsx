import { Suspense } from "react";
import { StaffTaskDetail } from "@/components/staff-tasks";
import { LoadingBlock } from "@/components/ui";

export default function Page({ params }: { params: Promise<{ taskId: string }> }) {
  return <Suspense fallback={<LoadingBlock label="Loading task…" />}><Detail params={params} /></Suspense>;
}

async function Detail({ params }: { params: Promise<{ taskId: string }> }) {
  const { taskId } = await params;
  return <StaffTaskDetail key={taskId} id={taskId} />;
}
