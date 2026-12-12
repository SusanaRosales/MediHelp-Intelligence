"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ReactNode } from "react";

const ENLACES = [
  ["/control", "Plano"],
  ["/control/gemelos", "Gemelos"],
  ["/control/cupo", "Cupo"],
  ["/control/institucion", "Institución"],
];

export function ControlMarco({ children }: { children: ReactNode }) {
  const ruta = usePathname();
  return (
    <div className="sistema control">
      <header className="barra-sistema">
        <Link href="/" className="puesto-link">Cambiar puesto</Link>
        <b>Control operativo</b>
        <nav>
          {ENLACES.map(([href, nombre]) => (
            <Link key={href} href={href} className={ruta === href ? "activa" : ""}>
              {nombre}
            </Link>
          ))}
        </nav>
      </header>
      {children}
    </div>
  );
}
