"use client";

import { useCallback, useEffect, useState } from "react";
import { Icono } from "../../components/Icono";
import { Aviso, Boton, Cabecera, Eyebrow, Tarjeta, Vacio } from "../../components/ui";
import { ErrorApi, pedir } from "../../lib/api";
import { cargarCola, decidir, Recomendacion } from "../../lib/decisiones";
import { legible, pct, posicion } from "../../lib/formato";
import { leerSesion } from "../../lib/sesion";

type Modelo = { id: string; nombre: string; version: string; estado: string; notas: string; aprobada_por: string | null };
type Escenario = {
  actual: { ocupadas: number; porcentaje: number };
  simulado: { ocupadas: number; porcentaje: number };
  optimizado: { ocupadas: number; porcentaje: number };
  gemelos_intactos: boolean;
};
type Resumen = {
  meta: number;
  banda_baja: number;
  banda_alta: number;
  aviso: number;
  areas: { codigo: string; nombre: string; ocupadas: number; total: number; porcentaje: number; porcentaje_entero: number }[];
  pronostico: Record<string, unknown> | null;
};
type Seguimiento = { comparaciones: number; mae_horas: number | null };

export default function Inteligencia() {
  const [cola, setCola] = useState<Recomendacion[]>([]);
  const [modelos, setModelos] = useState<Modelo[]>([]);
  const [resumen, setResumen] = useState<Resumen | null>(null);
  const [seguimiento, setSeguimiento] = useState<Seguimiento | null>(null);
  const [escenario, setEscenario] = useState<Escenario | null>(null);
  const [sello, setSello] = useState<{ ok: boolean; texto: string } | null>(null);
  const [mensajeModelo, setMensajeModelo] = useState("");
  const [demanda, setDemanda] = useState(20);
  const [quirofanos, setQuirofanos] = useState(1);
  const [alargue, setAlargue] = useState(true);
  const [retraso, setRetraso] = useState(false);

  const cargar = useCallback(() => {
    cargarCola().then(setCola).catch(() => setCola([]));
    pedir<Modelo[]>("/api/inteligencia/modelos").then(setModelos).catch(() => setModelos([]));
    pedir<Resumen>("/api/torre/resumen").then(setResumen).catch(() => undefined);
    pedir<Seguimiento>("/api/inteligencia/seguimiento").then(setSeguimiento).catch(() => undefined);
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  useEffect(() => {
    const espera = window.setTimeout(() => {
      pedir<Escenario>("/api/inteligencia/escenario", {
        method: "POST",
        body: JSON.stringify({
          demanda_factor: 1 + demanda / 100,
          quirofanos_mantenimiento: quirofanos,
          alargue_minutos: alargue ? 15 : 0,
          retraso_altas: retraso,
        }),
      })
        .then(setEscenario)
        .catch(() => setEscenario(null));
    }, 250);
    return () => window.clearTimeout(espera);
  }, [demanda, quirofanos, alargue, retraso]);

  async function resolver(aprobar: boolean) {
    const actual = cola[0];
    if (!actual) return;
    const resultado = await decidir(actual.id, aprobar);
    setSello({ ok: resultado.ok, texto: resultado.mensaje });
    if (resultado.ok) cargar();
  }

  async function aprobarModelo(id: string) {
    const sesion = leerSesion();
    if (!sesion) {
      setMensajeModelo("Identifíquese con una credencial de gestión para aprobar un modelo.");
      return;
    }
    try {
      await pedir(`/api/inteligencia/modelos/${id}/aprobar`, { method: "POST" }, sesion.pase);
      setMensajeModelo("Modelo aprobado para producción. La versión anterior quedó retirada.");
      cargar();
    } catch (exc) {
      setMensajeModelo(exc instanceof ErrorApi ? exc.message : "Ese modelo sigue en espera.");
    }
  }

  const actual = cola[0];
  const meta = resumen?.meta ?? 0.85;
  const baja = resumen?.banda_baja ?? 0.82;
  const alta = resumen?.banda_alta ?? 0.88;
  const recursos = (actual?.recursos || []).map((r) => r.codigo).filter(Boolean) as string[];

  return (
    <main className="p-6 flex flex-col gap-6">
      <section aria-label="Recomendación pendiente de decisión" className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Eyebrow>Decisión · una a la vez</Eyebrow>
            <span className="px-2.5 py-0.5 rounded-full bg-ambar-tinte border border-ambar font-mono text-label-sm text-on-ambar-tinte tabular-nums">
              {cola.length} {cola.length === 1 ? "pendiente" : "pendientes"}
            </span>
          </div>
          {sello && (
            <div className={`px-3.5 py-1 rounded-full border font-label text-label-sm ${sello.ok ? "bg-turquesa-tinte border-turquesa text-on-turquesa-tinte" : "bg-coral-tinte border-coral text-on-coral-tinte balanceo-rechazo"}`}>
              {sello.texto}
            </div>
          )}
        </div>
        {!actual ? (
          <Tarjeta><Vacio>No hay una recomendación en espera. La inteligencia predice y propone; no escribe el estado.</Vacio></Tarjeta>
        ) : (
          <article key={actual.id} className="entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex flex-col gap-1.5">
                <span className="font-label text-label-sm text-text-secondary">Qué</span>
                <h2 className="font-headline text-headline-md text-azul-oscuro">{actual.accion_propuesta}</h2>
              </div>
              {actual.tipo && <span className="px-3 py-1 rounded-full bg-surface-soft border border-border font-mono text-mono-md text-azul-oscuro">{legible(actual.tipo)}</span>}
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
              <div className="lg:col-span-7 flex flex-col gap-4">
                <div className="flex flex-col gap-1">
                  <span className="font-label text-label-sm text-text-secondary">Por qué</span>
                  <p className="font-body text-body-md text-text-primary text-pretty">{actual.motivo}</p>
                </div>
                {actual.beneficio && (
                  <div className="flex flex-col gap-1">
                    <span className="font-label text-label-sm text-text-secondary">Beneficio esperado</span>
                    <p className="font-body text-body-md text-text-primary text-pretty">{actual.beneficio}</p>
                  </div>
                )}
                {(recursos.length > 0 || actual.episodio_id) && (
                  <div className="flex flex-col gap-2">
                    <span className="font-label text-label-sm text-text-secondary">Recursos afectados</span>
                    <div className="flex flex-wrap items-center gap-2">
                      {recursos.map((codigo) => <span key={codigo} className="px-3 py-1 rounded-full bg-azul-tinte text-on-azul-tinte font-mono text-label-sm">{codigo}</span>)}
                      {actual.episodio_id && <span className="px-3 py-1 rounded-full bg-turquesa-tinte text-on-turquesa-tinte font-mono text-label-sm">{actual.episodio_id}</span>}
                    </div>
                  </div>
                )}
                {actual.riesgos && (
                  <div className="rounded-md bg-ambar-tinte border border-ambar px-4 py-3 flex items-start gap-2.5">
                    <Icono nombre="alerta" className="w-5 h-5 text-on-ambar-tinte shrink-0 mt-0.5" />
                    <div className="flex flex-col gap-0.5">
                      <span className="font-label text-label-sm text-on-ambar-tinte">Riesgos</span>
                      <span className="font-body text-label-lg text-on-ambar-tinte">{actual.riesgos}</span>
                    </div>
                  </div>
                )}
              </div>
              <div className="lg:col-span-5 bg-surface-soft border border-border rounded-md p-4 flex flex-col justify-between gap-4">
                {actual.impacto && (
                  <div className="flex flex-col gap-1">
                    <span className="font-label text-label-sm text-text-secondary">Efecto esperado</span>
                    <p className="font-body text-body-md text-azul-oscuro">{actual.impacto}</p>
                  </div>
                )}
                <div className="flex flex-col gap-2 pt-3 border-t border-border">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-text-secondary">Confianza del modelo</span>
                    <span className="font-mono text-mono-md text-azul-oscuro tabular-nums">{Math.round(actual.confianza * 100)} %</span>
                  </div>
                  <div className="h-2 rounded-full bg-surface border border-border overflow-hidden">
                    <div className="interp-500 h-full rounded-full bg-gradient-to-r from-azul-medio to-turquesa" style={{ width: `${Math.round(actual.confianza * 100)}%` }} />
                  </div>
                </div>
                <div className="flex items-center justify-end gap-3 pt-2">
                  <button type="button" onClick={() => resolver(false)} className="focus-ring px-5 py-2.5 rounded-full bg-surface border border-azul-oscuro text-azul-oscuro hover:bg-surface-soft font-label text-label-lg transition-colors duration-hover-focus">
                    Rechazar
                  </button>
                  <button type="button" onClick={() => resolver(true)} className="focus-ring px-6 py-2.5 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-lg transition-colors duration-hover-focus">
                    Aprobar
                  </button>
                </div>
              </div>
            </div>
          </article>
        )}
      </section>

      <Tarjeta etiqueta="Simulador de escenarios" className="gap-5">
        <Cabecera eyebrow="Escenarios · ¿qué pasa si…?" titulo="Proyección comparativa sin alterar la operación">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-turquesa-tinte border border-turquesa text-on-turquesa-tinte font-label text-label-sm">
            <Icono nombre="escudo" className="w-4 h-4" />
            <span>{escenario && !escenario.gemelos_intactos ? "Atención: el escenario tocó un gemelo" : "La simulación no toca los gemelos reales"}</span>
          </div>
        </Cabecera>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
          <div className="bg-surface-soft border border-border rounded-md p-4 flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <label htmlFor="ctrl-demanda" className="font-label text-label-sm text-azul-oscuro">Demanda adicional</label>
              <span className="font-mono text-mono-md text-on-turquesa-tinte tabular-nums">+{demanda} %</span>
            </div>
            <input id="ctrl-demanda" type="range" min={0} max={40} step={5} value={demanda} onChange={(e) => setDemanda(Number(e.target.value))} className="slider-turquesa focus-ring w-full" />
          </div>
          <div className="bg-surface-soft border border-border rounded-md p-4 flex items-center justify-between gap-3">
            <div className="flex flex-col">
              <span className="font-label text-label-sm text-azul-oscuro">Quirófanos en mantenimiento</span>
              <span className="font-body text-label-sm text-text-secondary">Salen del bloque</span>
            </div>
            <div className="inline-flex items-center gap-2">
              <button type="button" aria-label="Menos quirófanos" onClick={() => setQuirofanos((n) => Math.max(0, n - 1))} className="focus-ring w-8 h-8 rounded-full bg-surface border border-border text-azul-oscuro font-bold">-</button>
              <span className="font-mono text-title-md text-azul-oscuro w-5 text-center tabular-nums">{quirofanos}</span>
              <button type="button" aria-label="Más quirófanos" onClick={() => setQuirofanos((n) => Math.min(8, n + 1))} className="focus-ring w-8 h-8 rounded-full bg-surface border border-border text-azul-oscuro font-bold">+</button>
            </div>
          </div>
          <Conmutador titulo="Cirugías más largas" detalle="+15 min por caso" activo={alargue} alCambiar={setAlargue} />
          <Conmutador titulo="Altas retrasadas" detalle="Las camas tardan en liberarse" activo={retraso} alCambiar={setRetraso} />
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <Columna titulo="Actual" valor={escenario?.actual} meta={meta} baja={baja} alta={alta} tono="azul">
            {(resumen?.areas || []).filter((a) => a.total > 0).slice(0, 4).map((area) => (
              <div key={area.codigo} className="flex flex-col gap-1">
                <div className="flex justify-between"><span>{area.nombre}</span><span className="font-mono tabular-nums">{area.porcentaje_entero} %</span></div>
                <div className="h-2 rounded-full bg-surface-soft overflow-hidden">
                  <div className={`interp-500 h-full rounded-full ${area.porcentaje > (resumen?.aviso ?? 0.9) ? "bg-coral" : area.porcentaje > alta ? "bg-ambar" : "bg-azul-medio"}`} style={{ width: `${area.porcentaje_entero}%` }} />
                </div>
              </div>
            ))}
          </Columna>
          <Columna titulo="Simulado" valor={escenario?.simulado} meta={meta} baja={baja} alta={alta} tono="ambar">
            <p className="font-body text-label-sm text-text-secondary">Demanda +{demanda} %, {quirofanos} quirófano(s) fuera{alargue ? ", cirugías más largas" : ""}{retraso ? ", altas retrasadas" : ""}.</p>
          </Columna>
          <Columna titulo="Optimizado" valor={escenario?.optimizado} meta={meta} baja={baja} alta={alta} tono="turquesa">
            <p className="font-body text-label-sm text-text-secondary">Recuperando camas en limpieza antes de la siguiente admisión.</p>
          </Columna>
        </div>
      </Tarjeta>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <Tarjeta etiqueta="Versiones de modelos" className="xl:col-span-7">
          <Cabecera eyebrow="Modelos" titulo="Versiones y estado de aprobación" />
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-border font-label text-label-sm text-text-secondary">
                  <th className="py-3 pr-4">Versión</th>
                  <th className="py-3 pr-4">Estado</th>
                  <th className="py-3 pr-4">Notas</th>
                  <th className="py-3 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border font-body text-body-md">
                {modelos.map((modelo) => (
                  <tr key={modelo.id}>
                    <td className="py-3.5 pr-4 font-mono text-mono-md text-azul-oscuro">{modelo.nombre ? `${modelo.nombre}-` : ""}{modelo.version}</td>
                    <td className="py-3.5 pr-4"><PildoraModelo estado={modelo.estado} /></td>
                    <td className="py-3.5 pr-4 text-label-sm text-text-secondary">{modelo.notas}{modelo.aprobada_por ? ` · aprobó ${modelo.aprobada_por}` : ""}</td>
                    <td className="py-3.5 text-right">
                      {modelo.estado === "espera" ? <Boton onClick={() => aprobarModelo(modelo.id)}>Aprobar para producción</Boton> : <span className="font-label text-label-sm text-text-secondary">—</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {modelos.length === 0 && <Vacio>No hay modelos registrados.</Vacio>}
          </div>
          {mensajeModelo && <Aviso tono={mensajeModelo.startsWith("Modelo aprobado") ? "ok" : "ambar"}>{mensajeModelo}</Aviso>}
        </Tarjeta>

        <Tarjeta etiqueta="Error de predicción" className="xl:col-span-5">
          <Cabecera eyebrow="Error de predicción" titulo="Estancia estimada frente a real" />
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-surface-soft border border-border rounded-md px-5 py-4 flex flex-col gap-1">
              <span className="font-label text-label-sm text-text-secondary">Error medio absoluto</span>
              <span className="font-display text-headline-lg text-azul-oscuro tabular-nums">{seguimiento?.mae_horas != null ? `${seguimiento.mae_horas.toLocaleString("es-CO")} h` : "—"}</span>
            </div>
            <div className="bg-surface-soft border border-border rounded-md px-5 py-4 flex flex-col gap-1">
              <span className="font-label text-label-sm text-text-secondary">Episodios comparados</span>
              <span className="font-display text-headline-lg text-on-turquesa-tinte tabular-nums">{seguimiento?.comparaciones ?? "—"}</span>
            </div>
          </div>
          <p className="font-body text-label-sm text-text-secondary">
            Se compara la estancia estimada al ingreso con la real cuando el episodio cierra. Sin episodios cerrados no hay comparación.
          </p>
        </Tarjeta>
      </div>
    </main>
  );
}

function Conmutador({ titulo, detalle, activo, alCambiar }: { titulo: string; detalle: string; activo: boolean; alCambiar: (valor: boolean) => void }) {
  return (
    <div className="bg-surface-soft border border-border rounded-md p-4 flex items-center justify-between gap-3">
      <div className="flex flex-col">
        <span className="font-label text-label-sm text-azul-oscuro">{titulo}</span>
        <span className="font-body text-label-sm text-text-secondary">{detalle}</span>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={activo}
        aria-label={titulo}
        onClick={() => alCambiar(!activo)}
        className={`focus-ring w-12 h-7 rounded-full p-1 flex items-center transition-colors duration-state-change ${activo ? "bg-turquesa justify-end" : "bg-gris justify-start"}`}
      >
        <span className="w-5 h-5 rounded-full bg-surface block" />
      </button>
    </div>
  );
}

function Columna({ titulo, valor, meta, baja, alta, tono, children }: {
  titulo: string;
  valor?: { ocupadas: number; porcentaje: number };
  meta: number;
  baja: number;
  alta: number;
  tono: "azul" | "ambar" | "turquesa";
  children?: React.ReactNode;
}) {
  const caja = { azul: "border-border", ambar: "border-ambar bg-ambar-tinte/30", turquesa: "border-turquesa bg-turquesa-tinte/30" }[tono];
  const cifra = { azul: "text-azul-medio", ambar: "text-on-ambar-tinte", turquesa: "text-on-turquesa-tinte" }[tono];
  const aguja = { azul: "bg-azul-medio", ambar: "bg-ambar", turquesa: "bg-turquesa" }[tono];
  return (
    <div className={`border rounded-md p-4 flex flex-col gap-4 ${caja}`}>
      <div className="flex items-center justify-between">
        <span className="font-headline text-title-md text-azul-oscuro">{titulo}</span>
        <span className={`font-mono text-title-md tabular-nums ${cifra}`}>{valor ? pct(valor.porcentaje) : "—"}</span>
      </div>
      <div className="relative h-4 rounded-full bg-surface border border-border overflow-hidden">
        <div className="absolute inset-y-0 bg-turquesa-tinte" style={{ left: posicion(baja), width: `${parseFloat(posicion(alta)) - parseFloat(posicion(baja))}%` }} />
        <div className="absolute inset-y-0 w-0.5 bg-turquesa-hover" style={{ left: posicion(meta) }} />
        {valor && <div className={`aguja-ocupacion absolute inset-y-0 w-1 -ml-0.5 rounded-full ${aguja}`} style={{ left: posicion(valor.porcentaje) }} />}
      </div>
      <span className="font-mono text-label-sm text-text-secondary tabular-nums">{valor ? `${valor.ocupadas} camas ocupadas` : "Calculando…"}</span>
      <div className="flex flex-col gap-2.5 text-label-sm font-label">{children}</div>
    </div>
  );
}

function PildoraModelo({ estado }: { estado: string }) {
  if (estado === "produccion") return <span className="inline-flex items-center px-3 py-1 rounded-full bg-turquesa-tinte text-on-turquesa-tinte font-label text-label-sm">En producción</span>;
  if (estado === "espera") return <span className="inline-flex items-center px-3 py-1 rounded-full bg-ambar-tinte border border-ambar text-on-ambar-tinte font-label text-label-sm">En espera</span>;
  return <span className="inline-flex items-center px-3 py-1 rounded-full bg-surface-soft border border-border text-text-secondary font-label text-label-sm">{legible(estado)}</span>;
}
