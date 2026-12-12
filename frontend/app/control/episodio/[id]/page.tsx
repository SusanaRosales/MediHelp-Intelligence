"use client";

import { useEffect, useState } from "react";
import { pedir } from "../../../../lib/api";

type Tramo = { orden: number; ocurrido_en: string; clase: string; autor: string; texto: string };
type Hito = {
  codigo: string;
  nombre: string;
  ocurrido_en: string;
  automatico: boolean;
  canal: string;
  confianza: number;
  autor: string;
};
type TramoRecorrido = { desde: string; hasta: string; nombre: string; minutos: number };
type Recorrido = {
  hitos: Hito[];
  tramos: TramoRecorrido[];
  total_minutos: number;
  pendientes: string[];
  retraso_inicio_cirugia_min: number | null;
};
type Reporte = {
  id: string;
  paciente: string;
  servicio: string;
  estado: string;
  version_lectura: boolean;
  tramos: Tramo[];
  recorrido?: Recorrido;
};

function hora(iso: string) {
  return new Date(iso).toLocaleString("es-CO", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
}

function TablaRecorrido({ recorrido }: { recorrido: Recorrido }) {
  if (!recorrido.hitos.length) return null;
  const minutos = new Map(recorrido.tramos.map((t) => [t.hasta, t.minutos]));
  return (
    <section className="recorrido">
      <h2>Recorrido</h2>
      <table>
        <thead>
          <tr>
            <th>Hito</th>
            <th>Hora</th>
            <th>Registro</th>
            <th>Confianza</th>
            <th>Minutos desde el anterior</th>
          </tr>
        </thead>
        <tbody>
          {recorrido.hitos.map((hito) => (
            <tr key={hito.codigo}>
              <td>{hito.nombre}</td>
              <td>{hora(hito.ocurrido_en)}</td>
              <td>{hito.automatico ? `automático (${hito.canal})` : `manual · ${hito.autor}`}</td>
              <td>{Math.round(hito.confianza * 100)} %</td>
              <td>{minutos.has(hito.codigo) ? minutos.get(hito.codigo) : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="sub">
        Total {recorrido.total_minutos} min
        {recorrido.retraso_inicio_cirugia_min !== null && ` · inicio de cirugía ${recorrido.retraso_inicio_cirugia_min} min respecto a lo programado`}
        {recorrido.pendientes.length > 0 && ` · ${recorrido.pendientes.length} hitos pendientes`}
      </p>
    </section>
  );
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
      {reporte.recorrido && <TablaRecorrido recorrido={reporte.recorrido} />}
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
