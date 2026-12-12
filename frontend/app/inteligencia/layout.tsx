import type { ReactNode } from "react";
import Link from "next/link";

export default function InteligenciaLayout({ children }: { children: ReactNode }) {
  return (
    <div className="sistema inteligencia">
      <header className="barra-sistema papel">
        <Link href="/" className="puesto-link">Cambiar puesto</Link>
        <b>Inteligencia</b>
      </header>
      {children}
    </div>
  );
}
