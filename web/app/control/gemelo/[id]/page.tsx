"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { pedir } from "../../../../lib/api";
import { leerSesion } from "../../../../lib/sesion";

type Ficha = {
  recurso_id: string;
  codigo: string;
  nombre: string;
  tipo: string;
  area: string | null;
  piso: number | null;
  habitacion: string | null;
  tipo_cama: string | null;
  estado: string;
  estado_nombre: string;
  version: number;
  actualizado_en: string;
  paciente: string | null;
  episodio_id: string | null;
  ocupada_desde: string | null;
  disponible_estimada: string | null;
  estimacion: boolean;
  restricciones: {
    contingencia: boolean;
    contingencia_abierta: boolean;
    exige_inspeccion: boolean;
    prioridad_limpieza: number;
    mantenimiento: string | null;
    activa: boolean;
  };
  historial: {
    hora: string;
    autor: string;
    accion: string;
    estado_anterior: string | null;
    estado_nuevo: string | null;
    fuente: string;
  }[];
};

function hora(iso?: string | null) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("es-CO", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

export default function Gemelo({ params }: { params: { id: string } }) {
  const [ficha, setFicha] = useState<Ficha | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const sesion = leerSesion();
    const qs = sesion ? `?persona_id=${sesion.personaId}` : "";
    pedir<Ficha>(`/api/torre/recurso/${params.id}${qs}`)
      .then(setFicha)
      .catch(() => setError("No se pudo abrir este gemelo."));
  }, [params.id]);

  if (error) return <main className="dossier"><p>{error}</p></main>;
  if (!ficha) return <main className="dossier"><p>Abriendo el gemelo…</p></main>;

  return (
    <main className="dossier">
      <p className="kicker">{ficha.tipo} · {ficha.area || "sin área"}{ficha.piso ? ` · piso ${ficha.piso}` : ""}</p>
      <h1>{ficha.codigo}</h1>
      <p className="estado-grande">{ficha.estado_nombre}</p>
      <dl className="meta-gemelo">
        <div><dt>Nombre</dt><dd>{ficha.nombre}</dd></div>
        <div><dt>Habitación</dt><dd>{ficha.habitacion || "—"}</dd></div>
        <div><dt>Tipo de cama</dt><dd>{ficha.tipo_cama || "—"}</dd></div>
        <div><dt>Versión</dt><dd>{ficha.version}</dd></div>
        <div><dt>Actualizado</dt><dd>{hora(ficha.actualizado_en)}</dd></div>
        <div><dt>Ocupada desde</dt><dd>{hora(ficha.ocupada_desde)}</dd></div>
        <div><dt>Disponibilidad estimada</dt><dd>{ficha.estimacion ? hora(ficha.disponible_estimada) : "—"}</dd></div>
        <div><dt>Paciente</dt><dd>{ficha.paciente || "Oculto para este permiso"}</dd></div>
      </dl>
      {ficha.episodio_id && (
        <p><Link href={`/control/episodio/${ficha.episodio_id}`}>Abrir el reporte del episodio</Link></p>
      )}
      <h2>Restricciones</h2>
      <ul className="restricciones">
        <li>Activo: {ficha.restricciones.activa ? "sí" : "no"}</li>
        <li>Contingencia: {ficha.restricciones.contingencia ? (ficha.restricciones.contingencia_abierta ? "abierta" : "cerrada") : "no"}</li>
        <li>Exige inspección al cerrar limpieza: {ficha.restricciones.exige_inspeccion ? "sí" : "no"}</li>
        <li>Prioridad de limpieza: {ficha.restricciones.prioridad_limpieza || "sin marca"}</li>
        <li>Mantenimiento: {ficha.restricciones.mantenimiento || "—"}</li>
      </ul>
      <h2>Historial del gemelo</h2>
      <ol className="linea-tiempo">
        {ficha.historial.map((hecho, indice) => (
          <li key={`${hecho.hora}-${indice}`}>
            <time>{hora(hecho.hora)}</time>
            <div>
              <strong>{hecho.autor}</strong>
              <span>{hecho.accion.replaceAll("_", " ")} · {hecho.estado_anterior || "—"} → {hecho.estado_nuevo || "—"}</span>
              <em>{hecho.fuente}</em>
            </div>
          </li>
        ))}
      </ol>
    </main>
  );
}
