"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { pedir } from "../../lib/api";

type Estacion = { id: string; nombre: string; area: string | null };

export default function Acceso() {
  const router = useRouter();
  const [estaciones, setEstaciones] = useState<Estacion[]>([]);
  const [codigo, setCodigo] = useState("");

  useEffect(() => {
    pedir<Estacion[]>("/api/estaciones").then(setEstaciones).catch(() => setEstaciones([]));
  }, []);

  function entrar(evento: FormEvent) {
    evento.preventDefault();
    const id = codigo.trim();
    if (!id) return;
    if (id === "torre-muro" || id === "TORRE") router.push("/control");
    else if (id === "analitica" || id === "INTELIGENCIA") router.push("/inteligencia");
    else router.push(`/estacion?dispositivo=${encodeURIComponent(id)}`);
  }

  return (
    <main className="puestos">
      <p className="puestos-kicker">Acceso al sistema</p>
      <h1>Elija el puesto.</h1>
      <p className="puestos-texto">Cada puesto abre un solo sistema. La credencial se pide dentro de la estación o de la institución.</p>
      <form className="puestos-buscar" onSubmit={entrar}>
        <label htmlFor="puesto">Código del puesto</label>
        <input id="puesto" value={codigo} onChange={(e) => setCodigo(e.target.value)} placeholder="est-bloque" />
        <button type="submit">Entrar</button>
      </form>
      <div className="puestos-grid">
        <button className="puerta" type="button" onClick={() => router.push("/control")}>
          <span>torre-muro</span>
          <strong>Torre del turno</strong>
        </button>
        {estaciones.filter((estacion) => estacion.id !== "torre-muro").map((estacion) => (
          <button key={estacion.id} className="puerta estacion" type="button" onClick={() => router.push(`/estacion?dispositivo=${estacion.id}`)}>
            <span>{estacion.id}</span>
            <strong>{estacion.nombre}</strong>
            <em>{estacion.area || "sin área"}</em>
          </button>
        ))}
        <button className="puerta inteligencia" type="button" onClick={() => router.push("/inteligencia")}>
          <span>inteligencia</span>
          <strong>Pronóstico y decisión</strong>
        </button>
      </div>
    </main>
  );
}
