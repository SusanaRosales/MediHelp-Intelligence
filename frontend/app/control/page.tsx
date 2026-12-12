"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Banda } from "../../components/Banda";
import { pedir } from "../../lib/api";
import { leerSesion } from "../../lib/sesion";

type Cama = { recurso_id: string; codigo: string; area: string; piso: number; estado: string };
type Resumen = {
  turno_legible: string;
  ahora: string;
  ocupacion: { ocupadas: number; denominador: number; porcentaje: number; porcentaje_entero: number; disponibles: number; limpieza: number; reservadas: number };
  meta: number;
  banda_baja: number;
  banda_alta: number;
  alertas: { texto: string; hora: string | null }[];
};
type Gemelo = { recurso_id: string; codigo: string; tipo: string; estado_nombre: string; area: string | null };
type Ficha = {
  recurso_id: string;
  codigo: string;
  tipo: string;
  estado_nombre: string;
  area: string | null;
  habitacion: string | null;
  version: number;
  paciente: string | null;
  historial: { hora: string; autor: string; accion: string; estado_nuevo: string | null }[];
};

function hora(iso?: string | null) {
  if (!iso) return "";
  return new Date(iso).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" });
}

export default function Plano() {
  const [resumen, setResumen] = useState<Resumen | null>(null);
  const [camas, setCamas] = useState<Cama[]>([]);
  const [quirofanos, setQuirofanos] = useState<Cama[]>([]);
  const [piso, setPiso] = useState("");
  const [consulta, setConsulta] = useState("");
  const [hallazgos, setHallazgos] = useState<Gemelo[]>([]);
  const [ficha, setFicha] = useState<Ficha | null>(null);

  useEffect(() => {
    const cargar = () => {
      pedir<Resumen>("/api/torre/resumen").then(setResumen).catch(() => undefined);
      const qs = new URLSearchParams();
      if (piso) qs.set("piso", piso);
      pedir<{ camas: Cama[]; quirofanos: Cama[] }>(`/api/torre/plano?${qs}`).then((plano) => {
        setCamas(plano.camas);
        setQuirofanos(plano.quirofanos);
      }).catch(() => undefined);
    };
    cargar();
    const id = window.setInterval(cargar, 5000);
    return () => window.clearInterval(id);
  }, [piso]);

  useEffect(() => {
    const texto = consulta.trim();
    if (texto.length < 1) {
      setHallazgos([]);
      return;
    }
    const sesion = leerSesion();
    const qs = new URLSearchParams({ q: texto });
    if (sesion) qs.set("persona_id", sesion.personaId);
    pedir<Gemelo[]>(`/api/torre/gemelos?${qs}`).then((filas) => setHallazgos(filas.slice(0, 8))).catch(() => setHallazgos([]));
  }, [consulta]);

  const grupos = useMemo(() => {
    const mapa = new Map<string, Cama[]>();
    for (const cama of camas) {
      const clave = `Piso ${cama.piso} · ${cama.area}`;
      mapa.set(clave, [...(mapa.get(clave) || []), cama]);
    }
    return [...mapa.entries()];
  }, [camas]);

  function abrirFicha(id: string) {
    const sesion = leerSesion();
    const qs = sesion ? `?persona_id=${sesion.personaId}` : "";
    pedir<Ficha>(`/api/torre/recurso/${id}${qs}`).then(setFicha).catch(() => setFicha(null));
  }

  return (
    <main className="plano-vivo">
      <section className="plano-cuerpo">
        <div className="plano-cabecera">
          {resumen && <Banda ocupacion={resumen.ocupacion} meta={resumen.meta} baja={resumen.banda_baja} alta={resumen.banda_alta} />}
          <p>Turno de la {resumen?.turno_legible} · {hora(resumen?.ahora)}</p>
          <label>
            Piso
            <select value={piso} onChange={(e) => setPiso(e.target.value)}>
              <option value="">todos</option>
              {[1, 2, 3, 4, 5, 6, 7].map((n) => <option key={n}>{n}</option>)}
            </select>
          </label>
        </div>
        <div className="qx-linea">
          {quirofanos.map((qx) => (
            <button key={qx.recurso_id} type="button" className={`cama ${qx.estado}`} onClick={() => abrirFicha(qx.recurso_id)}>
              {qx.codigo}
            </button>
          ))}
        </div>
        {grupos.map(([nombre, lista]) => (
          <section key={nombre} className="area-bloque">
            <h2>{nombre}</h2>
            <div className="camas">
              {lista.map((cama) => (
                <button key={cama.recurso_id} type="button" className={`cama ${cama.estado}`} title={cama.estado} onClick={() => abrirFicha(cama.recurso_id)}>
                  {cama.codigo.replace("C-", "")}
                </button>
              ))}
            </div>
          </section>
        ))}
      </section>
      <aside className="riel-gemelos">
        {ficha && (
          <article className="panel-ficha">
            <button type="button" className="btn claro" onClick={() => setFicha(null)}>Cerrar</button>
            <h2>{ficha.codigo}</h2>
            <p>{ficha.tipo} · {ficha.area || "sin área"} · hab. {ficha.habitacion || "—"}</p>
            <p className="estado-grande">{ficha.estado_nombre}</p>
            <p>Versión {ficha.version}{ficha.paciente ? ` · ${ficha.paciente}` : ""}</p>
            <ul>
              {ficha.historial.slice(0, 4).map((hecho, indice) => (
                <li key={indice}>{hora(hecho.hora)} · {hecho.autor} · {hecho.accion.replaceAll("_", " ")}</li>
              ))}
            </ul>
            <Link href={`/control/gemelo/${ficha.recurso_id}`}>Ficha completa</Link>
          </article>
        )}
        <label htmlFor="buscar-gemelo">Buscar un gemelo</label>
        <input id="buscar-gemelo" value={consulta} onChange={(e) => setConsulta(e.target.value)} placeholder="C-3-214, QX-2, Pérez" />
        <ul>
          {hallazgos.map((gemelo) => (
            <li key={gemelo.recurso_id}>
              <button type="button" onClick={() => abrirFicha(gemelo.recurso_id)}>
                <strong>{gemelo.codigo}</strong>
                <span>{gemelo.tipo} · {gemelo.estado_nombre}</span>
              </button>
            </li>
          ))}
        </ul>
        {!consulta && !ficha && <p>Toque una cama. La ficha se abre a la derecha con el estado, la versión y los últimos eventos.</p>}
        <Link className="enlace-decision" href="/control/gemelos">Ver todos los gemelos</Link>
        {resumen?.alertas.slice(0, 4).map((alerta) => (
          <article key={alerta.texto} className="alerta">
            <time>{hora(alerta.hora)}</time>
            {alerta.texto}
          </article>
        ))}
      </aside>
    </main>
  );
}
