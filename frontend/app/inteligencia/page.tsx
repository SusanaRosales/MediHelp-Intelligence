"use client";

import { useEffect, useState } from "react";
import { ErrorApi, pedir } from "../../lib/api";
import { leerSesion } from "../../lib/sesion";

type Recomendacion = {
  id: string;
  accion_propuesta: string;
  motivo: string;
  beneficio: string;
  riesgos: string;
  impacto: string;
  confianza: number;
  recursos: { codigo?: string }[];
};

type Modelo = { id: string; version: string; estado: string; notas: string; aprobada_por: string | null };
type Escenario = {
  actual: { ocupadas: number; porcentaje: number };
  simulado: { ocupadas: number; porcentaje: number };
  optimizado: { ocupadas: number; porcentaje: number };
  gemelos_intactos: boolean;
};

function pct(valor: number) {
  return `${Math.round(valor * 100)}%`;
}

export default function Inteligencia() {
  const [cola, setCola] = useState<Recomendacion[]>([]);
  const [modelos, setModelos] = useState<Modelo[]>([]);
  const [escenario, setEscenario] = useState<Escenario | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [factor, setFactor] = useState("1.2");

  function cargar() {
    pedir<Recomendacion[]>("/api/decisiones").then(setCola).catch(() => setCola([]));
    pedir<Modelo[]>("/api/inteligencia/modelos").then(setModelos).catch(() => setModelos([]));
  }

  useEffect(() => { cargar(); }, []);

  async function decidir(aprobar: boolean) {
    const sesion = leerSesion();
    const actual = cola[0];
    if (!sesion || !actual) {
      setMensaje("Identifíquese en la torre con una credencial de gestión y vuelva a este puesto con la sesión abierta en este navegador.");
      return;
    }
    try {
      await pedir(`/api/decisiones/${actual.id}`, { method: "POST", body: JSON.stringify({ aprobar, dispositivo_id: "torre-muro" }) }, sesion.pase);
      setMensaje(aprobar ? "Aprobada. El núcleo registró el hecho a nombre de quien decidió." : "Rechazada. Ningún gemelo cambió.");
      cargar();
    } catch (exc) {
      setMensaje(exc instanceof ErrorApi ? exc.message : "No se pudo decidir.");
    }
  }

  async function simular() {
    const resultado = await pedir<Escenario>("/api/inteligencia/escenario", {
      method: "POST",
      body: JSON.stringify({ demanda_factor: Number(factor), quirofanos_mantenimiento: 2, retraso_altas: true }),
    });
    setEscenario(resultado);
  }

  async function aprobarModelo(id: string) {
    const sesion = leerSesion();
    if (!sesion) return;
    try {
      await pedir(`/api/inteligencia/modelos/${id}/aprobar`, { method: "POST" }, sesion.pase);
      cargar();
    } catch (exc) {
      setMensaje(exc instanceof ErrorApi ? exc.message : "Ese modelo sigue en espera.");
    }
  }

  const actual = cola[0];

  return (
    <main className="mesa">
      <p className="kicker">Predice y propone. No escribe el estado.</p>
      <section className="carta">
        {!actual && <h1>No hay una recomendación en espera.</h1>}
        {actual && (
          <>
            <p className="etiqueta">Confianza {Math.round(actual.confianza * 100)}%</p>
            <h1>{actual.accion_propuesta}</h1>
            <p>{actual.motivo}</p>
            <p>{actual.beneficio}</p>
            <p>{actual.riesgos}</p>
            <p>{actual.impacto}</p>
            {actual.recursos?.length > 0 && <p>Recursos: {actual.recursos.map((item) => item.codigo).filter(Boolean).join(", ")}</p>}
            <div className="decision-botones">
              <button className="btn" onClick={() => decidir(true)}>Aprobar</button>
              <button className="btn claro" onClick={() => decidir(false)}>Rechazar</button>
            </div>
          </>
        )}
        {mensaje && <p>{mensaje}</p>}
      </section>
      <section className="escenario">
        <h2>Escenario</h2>
        <p>Se calcula sobre una copia. Los gemelos reales no se mueven.</p>
        <label>
          Demanda
          <input value={factor} onChange={(e) => setFactor(e.target.value)} />
        </label>
        <button className="btn" onClick={() => simular()}>Comparar</button>
        {escenario && (
          <dl className="tres-cifras">
            <div><dt>Actual</dt><dd>{pct(escenario.actual.porcentaje)}</dd></div>
            <div><dt>Simulado</dt><dd>{pct(escenario.simulado.porcentaje)}</dd></div>
            <div><dt>Optimizado</dt><dd>{pct(escenario.optimizado.porcentaje)}</dd></div>
          </dl>
        )}
        {escenario && <p>{escenario.gemelos_intactos ? "Los gemelos reales siguen igual." : "Atención: el escenario tocó un gemelo."}</p>}
      </section>
      <section>
        <h2>Modelos</h2>
        <ul className="modelos">
          {modelos.map((modelo) => (
            <li key={modelo.id}>
              <strong>{modelo.version}</strong>
              <span>{modelo.estado}</span>
              <em>{modelo.notas}</em>
              {modelo.estado === "espera" && <button className="btn claro" onClick={() => aprobarModelo(modelo.id)}>Aprobar para producción</button>}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
