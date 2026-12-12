import type { ReactNode } from "react";
import { ControlMarco } from "../../components/ControlMarco";

export default function ControlLayout({ children }: { children: ReactNode }) {
  return <ControlMarco>{children}</ControlMarco>;
}
