"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Icono } from "../../components/Icono";
import { useContexto } from "../../components/Shell";
import { Aviso, Cabecera, Eyebrow, Tarjeta, Vacio } from "../../components/ui";
import { API, ErrorApi, pedir } from "../../lib/api";
import { MensajeFlujo, useFlujo } from "../../lib/flujo";
import { duracion, hora, legible } from "../../lib/formato";
import { leerSesion } from "../../lib/sesion";

type ResultadoPacienteNuevo = {
  paciente_id: string;
  alias: string;
  identificador: string;
  episodio_id: string;
  cama: string;
  quirofano: string;
  pdf: string;
  gemelo: string;
};
type ResultadoRecorridos = {
  dia: number;
  episodios: string[];
  cirugias_tardias: number;
  esperas_facturacion_largas: number;
  hospitalizados: number;
  ultima_salida: string | null;
};
type Reporte = { recorrido?: { tramos: { nombre: string; minutos: number }[] } };
type Linea = { id: number; momento: Date; clase: "aplicado" | "rechazado" | "alerta"; texto: string };

const FILTROS = ["todos", "aplicado", "rechazado", "alerta"] as const;
let contador = 0;

function mediana(valores: number[]) {
  const orden = [...valores].sort((a, b) => a - b);
  const mitad = Math.floor(orden.length / 2);
  return orden.length % 2 ? orden[mitad] : (orden[mitad - 1] + orden[mitad]) / 2;
}

function describir(mensaje: MensajeFlujo): Linea {
  const clase: Linea["clase"] = mensaje.tipo === "estado" ? "aplicado" : mensaje.tipo === "rechazo" ? "rechazado" : "alerta";
  const partes = [legible(mensaje.accion || mensaje.tipo)];
  if (mensaje.estado) partes.push(`→ ${legible(mensaje.estado)}`);
  if (mensaje.episodio_id) partes.push(`· ${mensaje.episodio_id}`);
  contador += 1;
  return { id: contador, momento: new Date(), clase, texto: partes.join(" ") };
}

export default function Laboratorio() {
  const ctx = useContexto(5000);
  const [pacientes, setPacientes] = useState(12);
  const [semilla, setSemilla] = useState(7);
  const [dia, setDia] = useState("");
  const [ocupado, setOcupado] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState<{ ok: boolean; texto: string } | null>(null);
  const [resultado, setResultado] = useState<ResultadoRecorridos | null>(null);
  const [tramos, setTramos] = useState<{ nombre: string; mediana: number }[]>([]);
  const [lineas, setLineas] = useState<Linea[]>([]);
  const [filtro, setFiltro] = useState<(typeof FILTROS)[number]>("todos");
  const [conectado, setConectado] = useState(false);
  const [salud, setSalud] = useState<boolean | null>(null);
  const [ultimoEpisodio, setUltimoEpisodio] = useState<string | null>(null);
  const [pacienteNuevo, setPacienteNuevo] = useState<ResultadoPacienteNuevo | null>(null);

  useFlujo(
    (mensajeFlujo) => setLineas((previas) => [describir(mensajeFlujo), ...previas].slice(0, 80)),
    setConectado,
  );

  useEffect(() => {
    pedir<{ estado: string }>("/api/salud").then((r) => setSalud(r.estado === "ok")).catch(() => setSalud(false));
    pedir<{ id: string }[]>("/api/reporte").then((filas) => setUltimoEpisodio(filas[0]?.id ?? null)).catch(() => undefined);
  }, []);

  async function operar(nombre: string, ruta: string, cuerpo?: unknown) {
    const sesion = leerSesion();
    if (!sesion) {
      setMensaje({ ok: false, texto: "Identifíquese con una credencial de gestión o administración para operar la simulación." });
      return null;
    }
    setOcupado(nombre);
    setMensaje(null);
    try {
      const respuesta = await pedir<unknown>(ruta, { method: "POST", body: cuerpo ? JSON.stringify(cuerpo) : undefined }, sesion.pase);
      return respuesta;
    } catch (exc) {
      setMensaje({ ok: false, texto: exc instanceof ErrorApi ? exc.message : "El motor no completó la operación." });
      return null;
    } finally {
      setOcupado(null);
    }
  }

  async function reiniciar() {
    const r = (await operar("reiniciar", "/api/simulacion/reiniciar")) as { ahora: string } | null;
    if (r) {
      setResultado(null);
      setPacienteNuevo(null);
      setTramos([]);
      setLineas([]);
      setMensaje({ ok: true, texto: `Jornada reiniciada. Reloj en ${hora(r.ahora)}.` });
    }
  }

  async function jornada() {
    const r = (await operar("jornada", "/api/simulacion/jornada")) as { episodio_id: string; cama: string; ocupadas: number } | null;
    if (r) {
      setUltimoEpisodio(r.episodio_id);
      setMensaje({ ok: true, texto: `Jornada documentada lista: ${r.episodio_id} en ${r.cama}. Ocupadas: ${r.ocupadas}.` });
    }
  }

  async function pacienteNuevoCaso() {
    const r = (await operar("paciente-nuevo", "/api/simulacion/paciente-nuevo")) as ResultadoPacienteNuevo | null;
    if (!r) return;
    setPacienteNuevo(r);
    setUltimoEpisodio(r.episodio_id);
    setMensaje({ ok: true, texto: `${r.alias} (${r.identificador}) recorrió el alta, los tratamientos y el egreso en ${r.cama}.` });
  }

  async function descargarHistoria() {
    if (!pacienteNuevo) return;
    try {
      const respuesta = await fetch(`${API}${pacienteNuevo.pdf}`, { cache: "no-store" });
      if (!respuesta.ok) throw new ErrorApi("No se pudo generar la historia clínica.");
      const blob = await respuesta.blob();
      const url = URL.createObjectURL(blob);
      const enlace = document.createElement("a");
      enlace.href = url;
      enlace.download = `historia-clinica-${pacienteNuevo.identificador}.pdf`;
      enlace.click();
      URL.revokeObjectURL(url);
    } catch (exc) {
      setMensaje({ ok: false, texto: exc instanceof ErrorApi ? exc.message : "No se pudo descargar el PDF." });
    }
  }

  async function recorridos() {
    const cuerpo: Record<string, number> = { pacientes, semilla };
    if (dia.trim() !== "") cuerpo.dia = Number(dia);
    const r = (await operar("recorridos", "/api/simulacion/recorridos", cuerpo)) as ResultadoRecorridos | null;
    if (!r) return;
    setResultado(r);
    setUltimoEpisodio(r.episodios[0] ?? null);
    setMensaje({ ok: true, texto: `${r.episodios.length} recorridos generados para el día ${r.dia}.` });
    const reportes = await Promise.all(r.episodios.map((id) => pedir<Reporte>(`/api/reporte/${id}`).catch(() => null)));
    const porTramo = new Map<string, number[]>();
    for (const reporte of reportes) {
      for (const tramo of reporte?.recorrido?.tramos || []) {
        porTramo.set(tramo.nombre, [...(porTramo.get(tramo.nombre) || []), tramo.minutos]);
      }
    }
    setTramos([...porTramo.entries()].map(([nombre, valores]) => ({ nombre, mediana: mediana(valores) })));
  }

  const ahora = ctx?.ahora ? new Date(ctx.ahora) : null;
  const fraccionDia = ahora ? (ahora.getHours() * 60 + ahora.getMinutes()) / 1440 : 0;
  const maximo = Math.max(1, ...tramos.map((t) => t.mediana));
  const medianaGeneral = tramos.length ? mediana(tramos.map((t) => t.mediana)) : 0;
  const umbralLargo = medianaGeneral * 2;
  const visibles = lineas.filter((l) => filtro === "todos" || l.clase === filtro);

  const comprobaciones = [
    { texto: "El motor responde (/api/salud)", ok: salud },
    { texto: "Flujo en vivo conectado", ok: conectado },
    { texto: "Contexto y ocupación cargados", ok: ctx ? true : null },
    { texto: "Institución de demostración (datos sintéticos)", ok: ctx ? ctx.es_simulacion : null },
    { texto: "Recorridos generados con hitos y tramos", ok: resultado ? tramos.length > 0 : null },
  ];

  return (
    <main className="p-6 flex flex-col gap-6">
      <section aria-label="Reloj de la jornada y enlaces rápidos" className="entra-cascada bg-azul-oscuro text-on-azul-oscuro rounded-lg p-6 mh-sombra flex flex-wrap items-center justify-between gap-6">
        <div className="flex items-center gap-6">
          <div className="relative w-32 h-32 inline-flex items-center justify-center shrink-0">
            <svg className="w-32 h-32 -rotate-90" viewBox="0 0 100 100" aria-hidden="true">
              <circle cx="50" cy="50" r="44" fill="none" stroke="#061A3D" strokeWidth="6" />
              <circle cx="50" cy="50" r="44" fill="none" stroke="#12C2B5" strokeWidth="6" strokeLinecap="round" strokeDasharray="276" strokeDashoffset={276 * (1 - fraccionDia)} style={{ transition: "stroke-dashoffset 600ms cubic-bezier(0.22,1,0.36,1)" }} />
            </svg>
            <div className="absolute flex flex-col items-center">
              <span className="font-mono text-headline-md text-on-azul-oscuro tabular-nums">{hora(ctx?.ahora)}</span>
              <span className="font-label text-label-sm text-turquesa">Jornada</span>
            </div>
          </div>
          <div className="flex flex-col gap-2">
            <span className="font-eyebrow text-eyebrow uppercase text-turquesa">Prueba de punta a punta</span>
            <h2 className="font-headline text-headline-md text-on-azul-oscuro">Simulación sobre gemelos sintéticos</h2>
            <p className="font-body text-body-md text-gris max-w-xl">Corra recorridos completos, observe los eventos en vivo y verifique la torre, la estación y el reporte.</p>
          </div>
        </div>
        <div className="flex flex-col items-end gap-2">
          <span className="font-label text-label-sm text-gris">Saltar con contexto</span>
          <div className="flex flex-wrap items-center gap-2.5">
            <Link href="/control" className="focus-ring px-4 py-2 rounded-full bg-azul-profundo border border-azul-medio hover:border-turquesa font-label text-label-sm transition-colors">Ir a la torre →</Link>
            {ultimoEpisodio && (
              <Link href={`/control/episodio/${ultimoEpisodio}`} className="focus-ring px-4 py-2 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-sm inline-flex items-center gap-2 transition-colors">
                Episodio <span className="px-2 py-0.5 rounded-full bg-azul-oscuro text-turquesa font-mono text-label-sm">{ultimoEpisodio}</span> →
              </Link>
            )}
            <Link href="/estacion?dispositivo=est-bloque" className="focus-ring px-4 py-2 rounded-full bg-azul-profundo border border-azul-medio hover:border-turquesa font-label text-label-sm transition-colors">Estación del bloque →</Link>
          </div>
        </div>
      </section>

      {mensaje && <Aviso tono={mensaje.ok ? "ok" : "error"}>{mensaje.texto}</Aviso>}

      <section aria-label="Controles de simulación" className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-4 gap-5">
        <article className="entra-cascada bg-surface border border-border rounded-lg p-5 mh-sombra flex flex-col justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <Eyebrow>Estado base</Eyebrow>
            <h3 className="font-headline text-title-md text-azul-oscuro">Reiniciar jornada</h3>
            <p className="font-body text-body-md text-text-secondary">Vuelve a sembrar la institución de demostración y pone el reloj a las 06:40.</p>
          </div>
          <button type="button" disabled={!!ocupado} onClick={reiniciar} className="focus-ring w-full py-2.5 px-4 rounded-full bg-surface-soft border border-azul-oscuro text-azul-oscuro hover:bg-azul-oscuro hover:text-on-azul-oscuro font-label text-label-sm transition-colors disabled:opacity-50">
            {ocupado === "reiniciar" ? "Reiniciando…" : "Reiniciar jornada (06:40)"}
          </button>
        </article>
        <article className="entra-cascada bg-surface border border-border rounded-lg p-5 mh-sombra flex flex-col justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <Eyebrow>Caso de referencia</Eyebrow>
            <h3 className="font-headline text-title-md text-azul-oscuro">Correr jornada documentada</h3>
            <p className="font-body text-body-md text-text-secondary">El episodio de referencia con todos sus tramos. Exige que la mañana arranque en 142 ocupadas.</p>
          </div>
          <button type="button" disabled={!!ocupado} onClick={jornada} className="focus-ring w-full py-2.5 px-4 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-sm transition-colors disabled:opacity-50">
            {ocupado === "jornada" ? "Corriendo…" : "Correr jornada documentada"}
          </button>
        </article>
        <article className="entra-cascada bg-surface border border-border rounded-lg p-5 mh-sombra flex flex-col justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <Eyebrow>Paciente nuevo</Eyebrow>
            <h3 className="font-headline text-title-md text-azul-oscuro">Simular paciente nuevo</h3>
            <p className="font-body text-body-md text-text-secondary">Crea a Camila Restrepo, recorre llegada, cama, tratamientos, procedimiento, cirugía, alta y limpieza. Al terminar queda el gemelo y el PDF.</p>
          </div>
          <button type="button" disabled={!!ocupado} onClick={pacienteNuevoCaso} className="focus-ring w-full py-2.5 px-4 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-sm transition-colors disabled:opacity-50">
            {ocupado === "paciente-nuevo" ? "Recorriendo…" : "Correr paciente nuevo"}
          </button>
        </article>
        <article className="entra-cascada bg-surface border border-border rounded-lg p-5 mh-sombra flex flex-col justify-between gap-4">
          <div className="flex flex-col gap-2">
            <Eyebrow>Lote sintético</Eyebrow>
            <h3 className="font-headline text-title-md text-azul-oscuro">Correr recorridos</h3>
            <div className="grid grid-cols-3 gap-2">
              <Numero etiqueta="Pacientes" valor={String(pacientes)} alCambiar={(v) => setPacientes(Number(v) || 1)} />
              <Numero etiqueta="Semilla" valor={String(semilla)} alCambiar={(v) => setSemilla(Number(v) || 1)} />
              <Numero etiqueta="Día" valor={dia} alCambiar={setDia} placeholder="auto" />
            </div>
          </div>
          <button type="button" disabled={!!ocupado} onClick={recorridos} className="focus-ring w-full py-2.5 px-4 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-sm transition-colors disabled:opacity-50">
            {ocupado === "recorridos" ? "Corriendo…" : "Correr recorridos"}
          </button>
        </article>
      </section>

      {pacienteNuevo && (
        <section aria-label="Resultado del paciente nuevo" className="entra-cascada bg-surface border border-border rounded-lg p-5 mh-sombra flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-col gap-1">
            <Eyebrow>Gemelo del paciente</Eyebrow>
            <h3 className="font-headline text-title-md text-azul-oscuro">{pacienteNuevo.alias} · {pacienteNuevo.identificador}</h3>
            <p className="font-body text-body-md text-text-secondary">Episodio {pacienteNuevo.episodio_id} · cama {pacienteNuevo.cama} · quirófano {pacienteNuevo.quirofano}</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Link href={pacienteNuevo.gemelo} className="focus-ring px-4 py-2 rounded-full bg-azul-oscuro text-on-azul-oscuro font-label text-label-sm">Abrir gemelo</Link>
            <button type="button" onClick={() => void descargarHistoria()} className="focus-ring px-4 py-2 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-sm">
              Descargar historia clínica (PDF)
            </button>
          </div>
        </section>
      )}

      {resultado && (
        <section aria-label="Resultados de recorridos" className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Cifra etiqueta="Episodios generados" valor={resultado.episodios.length} />
          <Cifra etiqueta="Cirugías con inicio tardío" valor={resultado.cirugias_tardias} ambar={resultado.cirugias_tardias > 0} />
          <Cifra etiqueta="Esperas de facturación > 60 min" valor={resultado.esperas_facturacion_largas} ambar={resultado.esperas_facturacion_largas > 0} />
          <Cifra etiqueta="Hospitalizados" valor={resultado.hospitalizados} turquesa />
        </section>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <Tarjeta etiqueta="Duración por tramo" className="xl:col-span-6">
          <Cabecera eyebrow="Tiempos por tramo" titulo="Duración mediana del recorrido">
            {tramos.length > 0 && <span className="px-3 py-1 rounded-full bg-surface-soft border border-border font-mono text-label-sm text-azul-oscuro">Mediana: {duracion(medianaGeneral)}</span>}
          </Cabecera>
          {tramos.length === 0 ? (
            <Vacio>Corra un lote de recorridos para ver la mediana de cada tramo.</Vacio>
          ) : (
            <div className="flex flex-col gap-3 pt-2">
              {tramos.map((tramo, indice) => {
                const largo = tramo.mediana > umbralLargo;
                return (
                  <div key={tramo.nombre} className="grid grid-cols-12 items-center gap-3 text-label-sm font-label">
                    <span className={`col-span-5 ${largo ? "text-on-ambar-tinte font-semibold" : "text-text-secondary"}`}>{tramo.nombre}</span>
                    <div className={`col-span-5 h-3 rounded-full overflow-hidden ${largo ? "bg-ambar-tinte" : "bg-surface-soft"}`}>
                      <div className={`barra-crece h-full rounded-full ${largo ? "bg-ambar" : "bg-turquesa"}`} style={{ width: `${(tramo.mediana / maximo) * 100}%`, animationDelay: `${indice * 60}ms` }} />
                    </div>
                    <span className={`col-span-2 text-right font-mono tabular-nums ${largo ? "text-on-ambar-tinte" : ""}`}>{duracion(tramo.mediana)}</span>
                  </div>
                );
              })}
            </div>
          )}
        </Tarjeta>

        <div className="xl:col-span-6 flex flex-col gap-6">
          <section aria-label="Consola de eventos en vivo" className="entra-cascada bg-azul-profundo text-on-azul-profundo rounded-lg p-5 mh-sombra flex flex-col gap-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="inline-flex items-center gap-2 font-eyebrow text-eyebrow uppercase text-turquesa">
                <span className={`w-2 h-2 rounded-full ${conectado ? "bg-turquesa respira-vivo" : "bg-gris"}`} />
                Consola de eventos en vivo
              </span>
              <div className="flex items-center gap-1.5">
                {FILTROS.map((f) => (
                  <button key={f} type="button" onClick={() => setFiltro(f)} aria-pressed={filtro === f} className={`focus-ring px-3 py-1 rounded-full font-label text-label-sm ${filtro === f ? "bg-turquesa text-on-turquesa" : "bg-azul-oscuro text-on-azul-oscuro"}`}>
                    {f === "todos" ? "Todos" : f}
                  </button>
                ))}
              </div>
            </div>
            <div className="bg-azul-oscuro/70 rounded-md p-3.5 font-mono text-mono-md flex flex-col gap-2 h-52 overflow-y-auto" aria-live="polite">
              {visibles.map((linea) => (
                <div key={linea.id} className="alerta-item flex items-start gap-3">
                  <span className="text-gris tabular-nums shrink-0">{linea.momento.toLocaleTimeString("es-CO", { hour12: false })}</span>
                  <span className={`shrink-0 ${linea.clase === "aplicado" ? "text-turquesa" : linea.clase === "rechazado" ? "text-coral" : "text-ambar"}`}>{linea.clase}</span>
                  <span className="text-on-azul-profundo">{linea.texto}</span>
                </div>
              ))}
              {visibles.length === 0 && <span className="text-gris">{conectado ? "Esperando eventos…" : "Conectando con el flujo del motor…"}</span>}
            </div>
          </section>

          <Tarjeta etiqueta="Comprobaciones automáticas" className="p-5">
            <div className="flex flex-col gap-0.5">
              <Eyebrow>Comprobaciones</Eyebrow>
              <h2 className="font-headline text-title-md text-azul-oscuro">Verificación de punta a punta</h2>
            </div>
            <ul className="flex flex-col gap-2.5">
              {comprobaciones.map((c) => (
                <li key={c.texto} className="flex items-center gap-3 px-3.5 py-2.5 rounded-md bg-surface-soft border border-border">
                  <span className={`w-6 h-6 rounded-full inline-flex items-center justify-center shrink-0 ${c.ok === null ? "bg-gris text-surface" : c.ok ? "bg-turquesa text-surface" : "bg-coral text-surface"}`}>
                    <Icono nombre={c.ok === null ? "reloj" : c.ok ? "check" : "cerrar"} className="w-3.5 h-3.5" grosor={2.25} />
                  </span>
                  <span className="font-label text-label-lg text-azul-oscuro">{c.texto}</span>
                  <span className="ml-auto font-mono text-label-sm text-text-secondary">{c.ok === null ? "pendiente" : c.ok ? "ok" : "falla"}</span>
                </li>
              ))}
            </ul>
          </Tarjeta>
        </div>
      </div>
    </main>
  );
}

function Numero({ etiqueta, valor, alCambiar, placeholder }: { etiqueta: string; valor: string; alCambiar: (valor: string) => void; placeholder?: string }) {
  return (
    <label className="flex flex-col gap-1 font-label text-label-sm text-text-secondary">
      {etiqueta}
      <input type="number" min={0} value={valor} placeholder={placeholder} onChange={(e) => alCambiar(e.target.value)} className="focus-ring rounded-md border border-border bg-surface-soft px-2.5 py-1.5 font-mono text-mono-md text-azul-oscuro w-full" />
    </label>
  );
}

function Cifra({ etiqueta, valor, ambar = false, turquesa = false }: { etiqueta: string; valor: number; ambar?: boolean; turquesa?: boolean }) {
  return (
    <div className={`entra-cascada border rounded-lg p-5 mh-sombra flex flex-col gap-1 ${ambar ? "bg-ambar-tinte border-ambar" : "bg-surface border-border"}`}>
      <span className={`font-label text-label-sm ${ambar ? "text-on-ambar-tinte" : "text-text-secondary"}`}>{etiqueta}</span>
      <span className={`font-display text-headline-lg tabular-nums ${ambar ? "text-on-ambar-tinte" : turquesa ? "text-on-turquesa-tinte" : "text-azul-oscuro"}`}>{valor}</span>
    </div>
  );
}
