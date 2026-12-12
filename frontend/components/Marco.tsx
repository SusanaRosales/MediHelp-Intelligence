"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { pedir } from "../lib/api";
import { cerrarSesion, leerSesion, Sesion } from "../lib/sesion";

type Contexto = {
  hospital: string;
  es_simulacion: boolean;
  ahora: string;
  turno: string;
  ocupacion: { porcentaje_entero: number; ocupadas: number; denominador: number };
};

const RUTAS = [
  ["/torre", "Torre"],
  ["/estacion", "Estación"],
  ["/decision", "Decisión"],
  ["/reporte", "Reporte"],
  ["/cupo", "Cupo"],
  ["/institucion", "Institución"],
];

function hora(iso?: string) {
  if (!iso) return "";
  return new Date(iso).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" });
}

export function Marco({ children }: { children: ReactNode }) {
  const ruta = usePathname();
  const router = useRouter();
  const [ctx, setCtx] = useState<Contexto | null>(null);
  const [sesion, setSesion] = useState<Sesion | null>(null);
  const torre = ruta.startsWith("/torre");

  useEffect(() => {
    setSesion(leerSesion());
    pedir<Contexto>("/api/contexto").then(setCtx).catch(() => setCtx(null));
  }, [ruta]);

  async function jornada() {
    const actual = leerSesion();
    if (!actual) return;
    await pedir("/api/simulacion/jornada", { method: "POST" }, actual.pase);
    router.refresh();
    window.location.reload();
  }

  const puedeCorrer = sesion && /gesti|administr/i.test(sesion.cargo);

  return (
    <div className={torre ? "tema-torre" : "tema-papel"}>
      {ctx?.es_simulacion && (
        <div className="franja">
          <span>Simulación · {ctx.hospital} · {hora(ctx.ahora)} · {ctx.turno}</span>
          {puedeCorrer && <button onClick={jornada}>Recorrer la jornada</button>}
        </div>
      )}
      <nav className="nav">
        {RUTAS.map(([href, nombre]) => (
          <Link key={href} href={href} className={ruta.startsWith(href) ? "activa" : ""}>
            {nombre}
          </Link>
        ))}
        {sesion && (
          <button className="salir" onClick={() => { cerrarSesion(); router.push("/"); }}>
            {sesion.nombre}
          </button>
        )}
      </nav>
      {children}
    </div>
  );
}
