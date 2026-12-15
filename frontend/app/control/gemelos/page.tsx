"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Cabecera, CAMPO, Tarjeta, Vacio } from "../../../components/ui";
import { pedir } from "../../../lib/api";
import { CELDA, PUNTO, tonoEstado } from "../../../lib/formato";
import { leerSesion } from "../../../lib/sesion";

type Gemelo = {
  recurso_id: string;
  codigo: string;
  nombre: string;
  tipo: string;
  estado: string;
  estado_nombre: string;
  area: string | null;
  piso: number | null;
  version: number;
  paciente: string | null;
  paciente_id?: string | null;
};

const TIPOS = [
  ["", "Todos"],
  ["cama", "Camas"],
  ["quirofano", "Quirófanos"],
  ["personal", "Personas"],
  ["equipo", "Equipos"],
  ["paciente", "Pacientes"],
];

function hrefGemelo(gemelo: Gemelo) {
  if (gemelo.tipo === "paciente") {
    const id = gemelo.paciente_id || gemelo.recurso_id.replace(/^rec-pac-/, "");
    return `/control/gemelo/paciente/${id}`;
  }
  return `/control/gemelo/${gemelo.recurso_id}`;
}

export default function Gemelos() {
  const [tipo, setTipo] = useState("cama");
  const [q, setQ] = useState("");
  const [filas, setFilas] = useState<Gemelo[] | null>(null);

  useEffect(() => {
    const sesion = leerSesion();
    const qs = new URLSearchParams();
    if (tipo) qs.set("tipo", tipo);
    if (q.trim()) qs.set("q", q.trim());
    if (sesion) qs.set("persona_id", sesion.personaId);
    const espera = window.setTimeout(() => {
      const ruta = tipo === "paciente" ? `/api/pacientes?${qs}` : `/api/torre/gemelos?${qs}`;
      pedir<Gemelo[]>(ruta).then(setFilas).catch(() => setFilas([]));
    }, 150);
    return () => window.clearTimeout(espera);
  }, [tipo, q]);

  return (
    <main className="p-6 flex flex-col gap-6">
      <Tarjeta etiqueta="Gemelos digitales">
        <Cabecera eyebrow="Gemelos digitales" titulo={`${filas?.length ?? "…"} recursos con estado vivo`} />
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex flex-wrap items-center gap-2 p-1.5 rounded-full bg-surface-soft border border-border" role="group" aria-label="Tipo de recurso">
            {TIPOS.map(([valor, nombre]) => (
              <button
                key={valor || "todos"}
                type="button"
                aria-pressed={tipo === valor}
                onClick={() => setTipo(valor)}
                className={`focus-ring px-3.5 py-1.5 rounded-full font-label text-label-sm transition-colors duration-hover-focus ${tipo === valor ? "bg-turquesa text-on-turquesa" : "text-text-secondary hover:text-azul-oscuro"}`}
              >
                {nombre}
              </button>
            ))}
          </div>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Buscar código o nombre" aria-label="Buscar código o nombre" className={`${CAMPO} flex-1 min-w-[220px]`} />
        </div>
        {filas === null ? (
          <div className="flex flex-col gap-2">{Array.from({ length: 6 }).map((_, i) => <div key={i} className="skeleton h-12 rounded-md" />)}</div>
        ) : filas.length === 0 ? (
          <Vacio>Ningún gemelo coincide con la búsqueda.</Vacio>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-border font-label text-label-sm text-text-secondary">
                  <th className="py-3 pr-4">Código</th>
                  <th className="py-3 pr-4">Estado</th>
                  <th className="py-3 pr-4">Área</th>
                  <th className="py-3 pr-4">Versión</th>
                  <th className="py-3">Paciente</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border font-body text-body-md">
                {filas.map((gemelo) => {
                  const tono = tonoEstado(gemelo.estado);
                  return (
                    <tr key={gemelo.recurso_id} className="hover:bg-surface-soft transition-colors duration-hover-focus">
                      <td className="py-3 pr-4">
                        <Link href={hrefGemelo(gemelo)} className="focus-ring font-mono text-mono-md text-azul-oscuro underline-offset-4 hover:underline">
                          {gemelo.codigo}
                        </Link>
                        <span className="block font-label text-label-sm text-text-secondary">{gemelo.nombre}</span>
                      </td>
                      <td className="py-3 pr-4">
                        <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full border font-label text-label-sm ${CELDA[tono]}`}>
                          <span className={`w-2 h-2 rounded-full ${PUNTO[tono]}`} />
                          {gemelo.estado_nombre}
                        </span>
                      </td>
                      <td className="py-3 pr-4 text-text-secondary">{gemelo.area || "—"}{gemelo.piso ? ` · piso ${gemelo.piso}` : ""}</td>
                      <td className="py-3 pr-4 font-mono text-mono-md text-text-secondary">v{gemelo.version}</td>
                      <td className="py-3 text-text-primary">{gemelo.paciente || ""}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Tarjeta>
    </main>
  );
}
