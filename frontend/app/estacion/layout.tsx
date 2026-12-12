import type { ReactNode } from "react";

export default function EstacionLayout({ children }: { children: ReactNode }) {
  return <div className="min-h-screen bg-surface">{children}</div>;
}
