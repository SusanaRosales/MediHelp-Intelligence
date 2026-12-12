"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Icono } from "../../components/Icono";
import { EscalaOcupacion } from "../../components/Ocupacion";
import { Boton, CAMPO, Eyebrow, Tarjeta } from "../../components/ui";
import { pedir } from "../../lib/api";
import { cargarCola, decidir, Recomendacion } from "../../lib/decisiones";
import { useFlujo } from "../../lib/flujo";
import { CELDA, hora, legible, PUNTO, Tono, tonoEstado } from "../../lib/formato";
import { leerSesion } from "../../lib/sesion";

type Cama = { recurso_id: string; codigo: string; area: string; piso: number; estado: string; estado_nombre?: string };
type Quirofano = { recurso_id: string; codigo: string; nombre: string; estado: string; estado_nombre: string; disponible_estimada: string | null };
type Area = { codigo: string; nombre: string; piso: number; ocupadas: number; total: number; porcentaje_entero: number };
type Resumen = {
  turno_legible: string;
  ahora: string;
  ocupacion: { ocupadas: number; denominador: number; porcentaje: number; porcentaje_entero: number };
  meta: number;
  banda_baja: number;
  banda_alta: number;
  aviso: number;
  areas: Area[];
  alertas: { codigo: string; texto: string; hora: string | null; severidad: "espera" | "aviso"; recurso_id: string | null }[];
  recomendaciones_pendientes: number;
};
type Gemelo = { recurso_id: string; codigo: string; tipo: string; estado: string; estado_nombre: string };
type Ficha = {
  recurso_id: string;
  codigo: string;
  tipo: string;
  estado: string;
  estado_nombre: string;
  area: string | null;
  piso: number | null;
  habitacion: string | null;
  version: number;
  paciente: string | null;
  episodio_id: string | null;
  disponible_estimada: string | null;
  estimacion: boolean;
  historial: { hora: string; autor: string; accion: string; estado_nuevo: string | null; resultado?: string }[];
};

const FILTROS: { valor: "todos" | Tono; nombre: string; clase: string }[] = [
  { valor: "todos", nombre: "Todas", clase: "bg-azul-oscuro text-on-azul-oscuro" },
  { valor: "turquesa", nombre: "Disponible", clase: "bg-turquesa-tinte text-on-turquesa-tinte" },
  { valor: "azul", nombre: "Ocupada / reservada", clase: "bg-azul-tinte text-on-azul-tinte" },
  { valor: "ambar", nombre: "Limpieza", clase: "bg-ambar-tinte text-on-ambar-tinte" },
  { valor: "coral", nombre: "Bloqueada", clase: "bg-coral-tinte text-on-coral-tinte" },
];

const INICIO_BLOQUE = 7;
const FIN_BLOQUE = 19;

function enBloque(iso: string | null | undefined) {
  if (!iso) return null;
  const fecha = new Date(iso);
  const horas = fecha.getHours() + fecha.getMinutes() / 60;
  return Math.min(100, Math.max(0, ((horas - INICIO_BLOQUE) / (FIN_BLOQUE - INICIO_BLOQUE)) * 100));
}

export default function Torre() {
  const [resumen, setResumen] = useState<Resumen | null>(null);
  const [camas, setCamas] = useState<Cama[] | null>(null);
  const [quirofanos, setQuirofanos] = useState<Quirofano[]>([]);
  const [piso, setPiso] = useState<number | null>(null);
  const [filtro, setFiltro] = useState<"todos" | Tono>("todos");
  const [recientes, setRecientes] = useState<Set<string>>(new Set());
  const [ficha, setFicha] = useState<Ficha | null>(null);
  const [cola, setCola] = useState<Recomendacion[]>([]);
  const [mensajeCola, setMensajeCola] = useState("");
  const [consulta, setConsulta] = useState("");
  const [hallazgos, setHallazgos] = useState<Gemelo[]>([]);
  const qxRef = useRef<HTMLElement>(null);

  const cargar = useCallback(() => {
    pedir<Resumen>("/api/torre/resumen").then(setResumen).catch(() => undefined);
    pedir<{ camas: Cama[]; quirofanos: Quirofano[] }>("/api/torre/plano")
      .then((plano) => {
        setCamas(plano.camas);
        setQuirofanos([...plano.quirofanos].sort((a, b) => a.codigo.localeCompare(b.codigo, "es", { numeric: true })));
      })
      .catch(() => setCamas((previo) => previo ?? []));
    cargarCola().then(setCola).catch(() => setCola([]));
  }, []);

  useEffect(() => {
    cargar();
    const id = window.setInterval(cargar, 10000);
    return () => window.clearInterval(id);
  }, [cargar]);

  useFlujo((mensaje) => {
    if (mensaje.recurso_id) {
      const id = mensaje.recurso_id;
      setRecientes((previo) => new Set(previo).add(id));
      window.setTimeout(() => setRecientes((previo) => {
        const siguiente = new Set(previo);
        siguiente.delete(id);
        return siguiente;
      }), 1400);
    }
    cargar();
  });

  useEffect(() => {
    const texto = consulta.trim();
    if (!texto) {
      setHallazgos([]);
      return;
    }
    const sesion = leerSesion();
    const qs = new URLSearchParams({ q: texto });
    if (sesion) qs.set("persona_id", sesion.personaId);
    const espera = window.setTimeout(() => {
      pedir<Gemelo[]>(`/api/torre/gemelos?${qs}`).then((filas) => setHallazgos(filas.slice(0, 6))).catch(() => setHallazgos([]));
    }, 200);
    return () => window.clearTimeout(espera);
  }, [consulta]);

  const pisos = useMemo(() => {
    const mapa = new Map<number, Set<string>>();
    for (const cama of camas || []) {
      if (!mapa.has(cama.piso)) mapa.set(cama.piso, new Set());
      mapa.get(cama.piso)!.add(cama.area);
    }
    return [...mapa.entries()].sort((a, b) => a[0] - b[0]).map(([numero, areas]) => ({ numero, areas: [...areas] }));
  }, [camas]);

  useEffect(() => {
    if (piso === null && pisos.length) setPiso(pisos.find((p) => p.numero === 3)?.numero ?? pisos[0].numero);
  }, [pisos, piso]);

  const visibles = (camas || []).filter((cama) => cama.piso === piso);
  const pisoActual = pisos.find((p) => p.numero === piso);
  const areasPiso = (resumen?.areas || []).filter((area) => area.piso === piso && area.total > 0);

  function abrirFicha(id: string) {
    const sesion = leerSesion();
    const qs = sesion ? `?persona_id=${sesion.personaId}` : "";
    pedir<Ficha>(`/api/torre/recurso/${id}${qs}`).then(setFicha).catch(() => setFicha(null));
  }

  async function resolver(aprobar: boolean) {
    const actual = cola[0];
    if (!actual) return;
    const resultado = await decidir(actual.id, aprobar);
    setMensajeCola(resultado.mensaje);
    if (resultado.ok) cargar();
  }

  const ahoraBloque = enBloque(resumen?.ahora);

  return (
    <>
      <main className="p-6 grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className={`lg:col-span-8 flex flex-col gap-6 ${ficha ? "plano-desenfocado" : ""}`}>
          <Tarjeta etiqueta="Plano de camas por piso" className="gap-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <Eyebrow>Plano del piso cama por cama</Eyebrow>
                <h2 className="font-headline text-headline-md text-azul-oscuro mt-0.5">
                  {pisoActual ? `Piso ${pisoActual.numero} · ${pisoActual.areas.join(" / ")} (${visibles.length} camas)` : "Cargando el plano…"}
                </h2>
                {areasPiso.length > 0 && (
                  <p className="font-mono text-mono-md text-text-secondary tabular-nums mt-1">
                    {areasPiso.map((area) => `${area.nombre} ${area.ocupadas}/${area.total} · ${area.porcentaje_entero} %`).join("  ·  ")}
                  </p>
                )}
              </div>
              <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filtrar camas por estado">
                {FILTROS.map((item) => (
                  <button
                    key={item.valor}
                    type="button"
                    aria-pressed={filtro === item.valor}
                    onClick={() => setFiltro(item.valor)}
                    className={`focus-ring px-3 py-1.5 rounded-full font-label text-label-sm transition-shadow ${item.clase} ${filtro === item.valor ? "ring-2 ring-offset-2 ring-turquesa" : ""}`}
                  >
                    {item.nombre}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 p-1.5 rounded-2xl bg-surface-soft border border-border" role="tablist" aria-label="Pisos de la clínica">
              {pisos.map((item) => (
                <button
                  key={item.numero}
                  type="button"
                  role="tab"
                  aria-selected={piso === item.numero}
                  onClick={() => setPiso(item.numero)}
                  className={`focus-ring px-3.5 py-1.5 rounded-full font-label text-label-sm transition-colors duration-hover-focus ${
                    piso === item.numero ? "bg-turquesa text-on-turquesa" : "text-text-secondary hover:text-azul-oscuro"
                  }`}
                >
                  {item.numero} · {item.areas[0]}
                </button>
              ))}
              {quirofanos.length > 0 && (
                <button
                  type="button"
                  onClick={() => qxRef.current?.scrollIntoView({ behavior: "smooth", block: "center" })}
                  className="focus-ring px-3.5 py-1.5 rounded-full text-text-secondary hover:text-azul-oscuro font-label text-label-sm"
                >
                  Bloque quirúrgico
                </button>
              )}
            </div>

            {camas === null ? (
              <div className="grid grid-cols-4 sm:grid-cols-7 gap-2.5" aria-hidden="true">
                {Array.from({ length: 14 }).map((_, i) => <div key={i} className="skeleton h-16 rounded-sm" />)}
              </div>
            ) : (
              <div className="grid grid-cols-3 sm:grid-cols-5 xl:grid-cols-7 gap-2.5">
                {visibles.map((cama) => {
                  const tono = tonoEstado(cama.estado);
                  const atenuada = filtro !== "todos" && filtro !== tono;
                  return (
                    <button
                      key={cama.recurso_id}
                      type="button"
                      onClick={() => abrirFicha(cama.recurso_id)}
                      title={`${cama.codigo} · ${cama.estado_nombre || legible(cama.estado)}`}
                      className={`onda-cambio focus-ring rounded-sm border p-2.5 flex flex-col items-start justify-between gap-1 text-left min-h-16 ${CELDA[tono]} ${atenuada ? "opacity-15" : ""} ${recientes.has(cama.recurso_id) ? "activa" : ""}`}
                    >
                      <span className="font-mono text-label-sm font-bold tabular-nums">{cama.codigo}</span>
                      <span className="font-label text-label-sm leading-tight">{cama.estado_nombre || legible(cama.estado)}</span>
                    </button>
                  );
                })}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-5 pt-3 border-t border-border text-label-sm font-label text-text-secondary">
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-turquesa-tinte border border-turquesa" />Disponible</span>
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-azul-tinte border border-azul-medio" />Ocupada / reservada</span>
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-ambar-tinte border border-ambar" />Limpieza / inspección</span>
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-coral-tinte border border-coral" />Bloqueada / mantenimiento</span>
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-surface-soft border border-gris" />Sin dato</span>
            </div>
          </Tarjeta>

          <section ref={qxRef} aria-label="Bloque quirúrgico" className="entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-4">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <Eyebrow>Bloque quirúrgico</Eyebrow>
                <h2 className="font-headline text-headline-md text-azul-oscuro mt-0.5">
                  Quirófanos {quirofanos[0]?.codigo ?? ""}{quirofanos.length > 1 ? ` a ${quirofanos[quirofanos.length - 1].codigo}` : ""} ({String(INICIO_BLOQUE).padStart(2, "0")}:00 – {FIN_BLOQUE}:00)
                </h2>
              </div>
              <span className="font-mono text-mono-md text-on-turquesa-tinte bg-turquesa-tinte px-3 py-1 rounded-full tabular-nums">Ahora: {hora(resumen?.ahora)}</span>
            </div>
            <div className="relative pt-2 overflow-x-auto">
              <div className="min-w-[640px]">
                <div className="grid grid-cols-12 pl-16 pb-4 font-mono text-label-sm text-text-secondary tabular-nums border-b border-border">
                  {Array.from({ length: 12 }).map((_, i) => <span key={i}>{String(INICIO_BLOQUE + i).padStart(2, "0")}:00</span>)}
                </div>
                <div className="relative flex flex-col divide-y divide-border">
                  {ahoraBloque !== null && ahoraBloque > 0 && ahoraBloque < 100 && (
                    <div className="absolute top-0 bottom-0 left-16 right-0 pointer-events-none z-20">
                      <div className="absolute top-0 bottom-0 w-0.5 bg-turquesa" style={{ left: `${ahoraBloque}%` }}>
                        <span className="absolute -top-3.5 -translate-x-1/2 px-2 py-0.5 rounded-full bg-turquesa text-on-turquesa font-mono text-label-sm">Ahora</span>
                      </div>
                    </div>
                  )}
                  {quirofanos.map((qx) => {
                    const tono = tonoEstado(qx.estado);
                    const desde = ahoraBloque ?? 0;
                    const hasta = enBloque(qx.disponible_estimada);
                    const conTramo = tono !== "turquesa" && hasta !== null && hasta > desde;
                    return (
                      <button
                        key={qx.recurso_id}
                        type="button"
                        onClick={() => abrirFicha(qx.recurso_id)}
                        className={`focus-ring flex items-center py-2.5 text-left onda-cambio ${recientes.has(qx.recurso_id) ? "activa" : ""}`}
                      >
                        <span className="w-16 font-mono text-mono-md text-azul-oscuro shrink-0">{qx.codigo}</span>
                        <span className="relative flex-1 h-7 bg-surface-soft rounded-sm flex items-center">
                          {conTramo ? (
                            <span className={`absolute top-1 bottom-1 rounded-full border flex items-center px-3 ${CELDA[tono]}`} style={{ left: `${desde}%`, width: `${Math.max(hasta! - desde, 8)}%` }}>
                              <span className="font-label text-label-sm whitespace-nowrap">{qx.estado_nombre} · hasta {hora(qx.disponible_estimada)}</span>
                            </span>
                          ) : (
                            <span className={`ml-3 inline-flex items-center gap-2 font-label text-label-sm ${tono === "turquesa" ? "text-on-turquesa-tinte" : "text-text-primary"}`}>
                              <span className={`w-2 h-2 rounded-full ${PUNTO[tono]}`} />
                              {qx.estado_nombre}
                            </span>
                          )}
                        </span>
                      </button>
                    );
                  })}
                  {quirofanos.length === 0 && <p className="py-4 font-body text-body-md text-text-secondary">Sin quirófanos registrados.</p>}
                </div>
              </div>
            </div>
          </section>
        </div>

        <div className="lg:col-span-4 flex flex-col gap-6">
          <Tarjeta etiqueta="Ocupación hospitalaria">
            <div className="flex items-center justify-between gap-2">
              <Eyebrow>Ocupación global</Eyebrow>
              {resumen && <span className="font-mono text-mono-md text-on-turquesa-tinte bg-turquesa-tinte px-2.5 py-0.5 rounded-full">Meta {Math.round(resumen.meta * 100)} %</span>}
            </div>
            {resumen ? (
              <>
                <div className="flex items-baseline justify-between gap-3">
                  <span className="font-display text-headline-lg text-azul-oscuro tabular-nums">{resumen.ocupacion.porcentaje_entero} %</span>
                  <span className="font-body text-body-md text-text-secondary tabular-nums">{resumen.ocupacion.ocupadas} / {resumen.ocupacion.denominador} camas</span>
                </div>
                <EscalaOcupacion valor={resumen.ocupacion.porcentaje} meta={resumen.meta} baja={resumen.banda_baja} alta={resumen.banda_alta} aviso={resumen.aviso} />
                <p className="font-body text-label-sm text-text-secondary">Turno de la {resumen.turno_legible} · {hora(resumen.ahora)}</p>
              </>
            ) : (
              <div className="skeleton h-20 rounded-md" />
            )}
          </Tarjeta>

          <Tarjeta etiqueta="Alertas activas" className="gap-3.5">
            <div className="flex items-center justify-between gap-2">
              <Eyebrow>Alertas del turno</Eyebrow>
              <span className="font-mono text-mono-md text-on-ambar-tinte bg-ambar-tinte px-2.5 py-0.5 rounded-full tabular-nums">{resumen?.alertas.length ?? 0} activas</span>
            </div>
            <div className="flex flex-col gap-3 max-h-[420px] overflow-y-auto pr-1">
              {(resumen?.alertas || []).map((alerta, indice) => {
                const aviso = alerta.severidad === "aviso";
                return (
                  <article
                    key={`${alerta.codigo}-${alerta.texto}`}
                    className={`${indice === 0 && aviso ? "alerta-ambar-latido" : "alerta-item"} border border-border border-l-4 rounded-md p-3.5 flex flex-col gap-1 ${
                      alerta.codigo === "saturacion" ? "bg-coral-tinte border-l-coral" : aviso ? "bg-ambar-tinte border-l-ambar" : "bg-surface-soft border-l-azul-medio"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-label-sm text-text-secondary tabular-nums">{hora(alerta.hora)}</span>
                      <span className="font-label text-label-sm text-text-primary">{legible(alerta.codigo)}</span>
                    </div>
                    <p className="font-body text-label-sm text-text-primary">{alerta.texto}</p>
                  </article>
                );
              })}
              {resumen && resumen.alertas.length === 0 && <p className="font-body text-label-sm text-text-secondary">Sin alertas en este momento.</p>}
            </div>
          </Tarjeta>

          <Tarjeta etiqueta="Cola de recomendaciones" className="gap-3.5">
            <div className="flex items-center justify-between gap-2">
              <Eyebrow>Recomendaciones</Eyebrow>
              <span className="px-2.5 py-0.5 rounded-full bg-ambar-tinte text-on-ambar-tinte font-label text-label-sm tabular-nums">
                {cola.length} {cola.length === 1 ? "pendiente" : "pendientes"}
              </span>
            </div>
            {cola[0] ? (
              <div className="bg-surface-soft border border-border rounded-md p-4 flex flex-col gap-3">
                <p className="font-label text-label-lg text-azul-oscuro">{cola[0].accion_propuesta}</p>
                <p className="font-body text-label-sm text-text-secondary">{cola[0].motivo}</p>
                <div className="flex flex-wrap items-center gap-2">
                  <Boton onClick={() => resolver(true)}>Aprobar</Boton>
                  <Boton variante="secundario" onClick={() => resolver(false)}>Descartar</Boton>
                  <Link href="/inteligencia" className="focus-ring ml-auto font-label text-label-sm text-on-turquesa-tinte underline">Ver detalle</Link>
                </div>
              </div>
            ) : (
              <p className="font-body text-label-sm text-text-secondary">No hay recomendaciones en espera.</p>
            )}
            {mensajeCola && <p className="font-body text-label-sm text-text-secondary">{mensajeCola}</p>}
          </Tarjeta>

          <Tarjeta etiqueta="Buscar un gemelo" className="gap-3">
            <label htmlFor="buscar-gemelo" className="flex items-center justify-between">
              <Eyebrow>Buscar un gemelo</Eyebrow>
              <Link href="/control/gemelos" className="focus-ring font-label text-label-sm text-on-turquesa-tinte underline">Ver todos</Link>
            </label>
            <input id="buscar-gemelo" value={consulta} onChange={(e) => setConsulta(e.target.value)} placeholder="C-3-214, QX-2, Pérez" className={`${CAMPO} font-mono`} />
            {hallazgos.length > 0 && (
              <ul className="flex flex-col divide-y divide-border border border-border rounded-md">
                {hallazgos.map((gemelo) => (
                  <li key={gemelo.recurso_id}>
                    <button type="button" onClick={() => abrirFicha(gemelo.recurso_id)} className="focus-ring w-full flex items-center justify-between gap-3 px-3.5 py-2.5 text-left hover:bg-surface-soft">
                      <span className="font-mono text-mono-md text-azul-oscuro">{gemelo.codigo}</span>
                      <span className="inline-flex items-center gap-1.5 font-label text-label-sm text-text-secondary">
                        <span className={`w-2 h-2 rounded-full ${PUNTO[tonoEstado(gemelo.estado)]}`} />
                        {legible(gemelo.tipo)} · {gemelo.estado_nombre}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Tarjeta>
        </div>
      </main>

      {ficha && <PanelFicha ficha={ficha} cerrar={() => setFicha(null)} />}
    </>
  );
}

function PanelFicha({ ficha, cerrar }: { ficha: Ficha; cerrar: () => void }) {
  const tono = tonoEstado(ficha.estado);
  useEffect(() => {
    const alTeclear = (evento: KeyboardEvent) => evento.key === "Escape" && cerrar();
    window.addEventListener("keydown", alTeclear);
    return () => window.removeEventListener("keydown", alTeclear);
  }, [cerrar]);

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-azul-oscuro/25" onClick={cerrar}>
      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby="ficha-codigo"
        onClick={(e) => e.stopPropagation()}
        className="panel-spring w-full max-w-md h-full overflow-y-auto bg-surface border-l border-border p-6 mh-sombra-flotante flex flex-col justify-between gap-6"
      >
        <div className="flex flex-col gap-5">
          <div className="flex items-center justify-between gap-4 pb-4 border-b border-border">
            <div>
              <Eyebrow>Ficha de recurso</Eyebrow>
              <h2 id="ficha-codigo" className="font-mono text-headline-md text-azul-oscuro mt-0.5">{ficha.codigo}</h2>
            </div>
            <button type="button" onClick={cerrar} aria-label="Cerrar ficha" className="focus-ring w-10 h-10 rounded-full bg-surface-soft border border-border text-azul-oscuro inline-flex items-center justify-center">
              <Icono nombre="cerrar" />
            </button>
          </div>
          <div className="flex items-center justify-between gap-3">
            <span className="font-body text-body-md text-text-secondary">
              {legible(ficha.tipo)} · {ficha.area || "sin área"}{ficha.piso ? ` · piso ${ficha.piso}` : ""}{ficha.habitacion ? ` · hab. ${ficha.habitacion}` : ""}
            </span>
            <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full font-label text-label-sm border ${CELDA[tono]}`}>
              <span className={`w-2 h-2 rounded-full ${PUNTO[tono]}`} />
              {ficha.estado_nombre}
            </span>
          </div>
          <div className="bg-surface-soft border border-border rounded-md p-4 flex flex-col gap-1.5">
            <span className="font-label text-label-sm text-text-secondary">Paciente y episodio</span>
            <span className="font-title text-title-md text-azul-oscuro">
              {ficha.paciente || (ficha.episodio_id ? "Paciente reservado para este permiso" : "Sin episodio activo")}
              {ficha.episodio_id ? ` · ${ficha.episodio_id}` : ""}
            </span>
            <span className="font-mono text-label-sm text-text-secondary">
              Versión v{ficha.version}{ficha.estimacion && ficha.disponible_estimada ? ` · disponible estimada ${hora(ficha.disponible_estimada)}` : ""}
            </span>
          </div>
          <div className="flex flex-col gap-2">
            <span className="font-label text-label-sm text-text-secondary">Últimos eventos</span>
            <ol className="relative border-l-2 border-border ml-2.5 pl-5 flex flex-col gap-3">
              {ficha.historial.slice(0, 4).map((hecho, indice) => (
                <li key={indice} className="relative">
                  <span className={`absolute -left-[27px] top-1 w-3 h-3 rounded-full ring-4 ring-surface ${hecho.resultado === "rechazado" ? "bg-coral" : "bg-turquesa"}`} aria-hidden="true" />
                  <span className="block font-mono text-label-sm text-azul-oscuro tabular-nums">{hora(hecho.hora)} · {hecho.autor}</span>
                  <span className="block font-label text-label-sm text-text-primary">{legible(hecho.accion)}{hecho.estado_nuevo ? ` → ${legible(hecho.estado_nuevo)}` : ""}</span>
                </li>
              ))}
              {ficha.historial.length === 0 && <li className="font-body text-label-sm text-text-secondary">Sin eventos.</li>}
            </ol>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link href={`/control/gemelo/${ficha.recurso_id}`} className="focus-ring inline-flex items-center gap-2 px-4 py-2 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-sm">
              Ficha completa y acciones <Icono nombre="flecha" className="w-4 h-4" />
            </Link>
            {ficha.episodio_id && (
              <Link href={`/control/episodio/${ficha.episodio_id}`} className="focus-ring px-4 py-2 rounded-full bg-surface-soft border border-border text-azul-oscuro hover:border-turquesa font-label text-label-sm">
                Ver recorrido
              </Link>
            )}
          </div>
        </div>
        <span className="font-mono text-label-sm text-text-secondary pt-4 border-t border-border">Trazabilidad activa · cada cambio queda en el historial del gemelo</span>
      </aside>
    </div>
  );
}
