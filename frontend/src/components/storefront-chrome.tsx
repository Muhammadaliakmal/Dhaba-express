"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { workspaceForPath } from "@/lib/workspaces";

export function StorefrontChrome({ children }: { children: ReactNode }) {
  return workspaceForPath(usePathname()) ? null : children;
}
