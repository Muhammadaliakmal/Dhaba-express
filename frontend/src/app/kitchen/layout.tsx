import type { ReactNode } from "react";
import { OperationsLayout } from "@/components/operations-shell";

export default function Layout({ children }: { children: ReactNode }) {
  return <OperationsLayout role="kitchen_staff">{children}</OperationsLayout>;
}
