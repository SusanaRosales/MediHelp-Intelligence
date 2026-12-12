"use client";

import { useEffect, useState } from "react";
import { pedir } from "../../../../lib/api";

type Tramo = { orden: number; ocurrido_en: string; clase: string; autor: string; texto: string };
type Reporte = { id: string; paciente: string; servicio: string; estado: string; version_lectura: boolean; tramos: Tramo[] };

function hora(iso: string) {
  return new Date(iso).toLocaleString("es-CO", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
}

export default function Episodio({ params }: { params: { id: string } }) {
  const [reporte, setReporte] = useState<Reporte | null>(null);
  useEffect(() => {
    pedir<Reporte>(`/api/reporte/${params.id}`).then(setReporte).catch(() => setReporte(null));
  }, [params.id]);
  if (!reporte) return <main className="hoja reporte"><p>Abriendo el reporte…</p></main>;
  return (
    <main className="hoja reporte">
      <h1>{reporte.paciente}</h1>
      <p className="sub">{reporte.id} · {reporte.servicio.replaceAll("_", " ")} · {reporte.version_lectura ? "versión de lectura" : reporte.estado}</p>
      {reporte.tramos.map((tramo) => (
        <article key={tramo.orden} className={`tramo ${tramo.clase}`}>
          <time>{hora(tramo.ocurrido_en)}</time>
          <div>
            <div className="autor">{tramo.autor}</div>
            {tramo.texto}
          </div>
        </article>
      ))}
    </main>
  );
}
