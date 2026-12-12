"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { pedir } from "../../../lib/api";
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
};

const TIPOS = [
  ["", "Todos"],
  ["cama", "Camas"],
  ["quirofano", "Quirófanos"],
  ["personal", "Personas"],
  ["equipo", "Equipos"],
];

export default function Gemelos() {
  const [tipo, setTipo] = useState("cama");
  const [q, setQ] = useState("");
  const [filas, setFilas] = useState<Gemelo[]>([]);

  useEffect(() => {
    const sesion = leerSesion();
    const qs = new URLSearchParams();
    if (tipo) qs.set("tipo", tipo);
    if (q.trim()) qs.set("q", q.trim());
    if (sesion) qs.set("persona_id", sesion.personaId);
    pedir<Gemelo[]>(`/api/torre/gemelos?${qs}`).then(setFilas).catch(() => setFilas([]));
  }, [tipo, q]);

  return (
    <main className="indice-gemelos">
      <header>
        <h1>Gemelos</h1>
        <p>{filas.length} recursos con estado vivo.</p>
      </header>
      <div className="filtros-gemelos">
        {TIPOS.map(([valor, nombre]) => (
          <button key={valor || "todos"} className={tipo === valor ? "sel" : ""} onClick={() => setTipo(valor)}>{nombre}</button>
        ))}
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Buscar código o nombre" />
      </div>
      <div className="tabla-gemelos">
        {filas.map((gemelo) => (
          <Link key={gemelo.recurso_id} href={`/control/gemelo/${gemelo.recurso_id}`} className="fila-gemelo">
            <b>{gemelo.codigo}</b>
            <span className={`punto ${gemelo.estado}`} />
            <span>{gemelo.estado_nombre}</span>
            <span>{gemelo.area || "—"}{gemelo.piso ? ` · piso ${gemelo.piso}` : ""}</span>
            <span>v{gemelo.version}</span>
            <span>{gemelo.paciente || ""}</span>
          </Link>
        ))}
      </div>
    </main>
  );
}
