import type { ReactNode } from "react";
import Link from "next/link";

export default function EstacionLayout({ children }: { children: ReactNode }) {
  return (
    <div className="sistema estacion-sistema">
      <header className="barra-sistema papel">
        <Link href="/" className="puesto-link">Cambiar puesto</Link>
        <b>Estación</b>
      </header>
      {children}
    </div>
  );
}
