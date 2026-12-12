"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Icono } from "../../../components/Icono";
import { Cabecera, Tarjeta, Vacio } from "../../../components/ui";
import { pedir } from "../../../lib/api";
import { fechaHora, legible } from "../../../lib/formato";

type Episodio = {
  id: string;
  paciente: string;
  servicio: string;
  estado: string;
  abierto_en: string;
  cerrado_en: string | null;
  reingreso: boolean;
};

export default function Recorridos() {
  const [filas, setFilas] = useState<Episodio[] | null>(null);
  const [abiertos, setAbiertos] = useState(false);

  useEffect(() => {
    setFilas(null);
    pedir<Episodio[]>(`/api/reporte${abiertos ? "?abiertos=true" : ""}`).then(setFilas).catch(() => setFilas([]));
  }, [abiertos]);

  return (
    <main className="p-6 flex flex-col gap-6">
      <Tarjeta etiqueta="Episodios">
        <Cabecera eyebrow="Recorrido del paciente" titulo="Episodios recientes">
          <div className="flex items-center gap-2 p-1.5 rounded-full bg-surface-soft border border-border" role="group" aria-label="Filtrar episodios">
            {[false, true].map((valor) => (
              <button
                key={String(valor)}
                type="button"
                aria-pressed={abiertos === valor}
                onClick={() => setAbiertos(valor)}
                className={`focus-ring px-3.5 py-1.5 rounded-full font-label text-label-sm ${abiertos === valor ? "bg-turquesa text-on-turquesa" : "text-text-secondary hover:text-azul-oscuro"}`}
              >
                {valor ? "Solo abiertos" : "Todos"}
              </button>
            ))}
          </div>
        </Cabecera>
        {filas === null ? (
          <div className="flex flex-col gap-2">{Array.from({ length: 5 }).map((_, i) => <div key={i} className="skeleton h-14 rounded-md" />)}</div>
        ) : filas.length === 0 ? (
          <Vacio>No hay episodios todavía. Puede generarlos desde el Laboratorio de pruebas.</Vacio>
        ) : (
          <div className="divide-y divide-border border border-border rounded-md">
            {filas.map((fila) => (
              <Link key={fila.id} href={`/control/episodio/${fila.id}`} className="focus-ring flex flex-wrap items-center justify-between gap-3 px-4 py-3 hover:bg-surface-soft transition-colors duration-hover-focus">
                <span className="flex items-center gap-3 min-w-0">
                  <span className="font-mono text-mono-md text-azul-oscuro">{fila.id}</span>
                  <span className="font-label text-label-lg text-text-primary truncate">{fila.paciente}</span>
                  {fila.reingreso && <span className="px-2 py-0.5 rounded-full bg-ambar-tinte text-on-ambar-tinte font-label text-label-sm">Reingreso</span>}
                </span>
                <span className="flex items-center gap-3 font-label text-label-sm text-text-secondary">
                  <span>{legible(fila.servicio)}</span>
                  <span className="font-mono tabular-nums">{fechaHora(fila.abierto_en)}</span>
                  <span className={`px-2.5 py-0.5 rounded-full ${fila.estado === "cerrado" ? "bg-surface-soft border border-border" : "bg-turquesa-tinte text-on-turquesa-tinte"}`}>{legible(fila.estado)}</span>
                  <Icono nombre="derecha" className="w-4 h-4" />
                </span>
              </Link>
            ))}
          </div>
        )}
      </Tarjeta>
    </main>
  );
}
