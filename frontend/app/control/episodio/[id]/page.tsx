"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Icono } from "../../../../components/Icono";
import { Aviso, Eyebrow } from "../../../../components/ui";
import { pedir } from "../../../../lib/api";
import { useFlujo } from "../../../../lib/flujo";
import { duracion, hora, legible } from "../../../../lib/formato";

type TramoReporte = { orden: number; ocurrido_en: string; clase: string; autor: string; texto: string };
type Hito = {
  codigo: string;
  nombre: string;
  ocurrido_en: string;
  automatico: boolean;
  canal: string;
  confianza: number;
  autor: string;
};
type TramoRecorrido = { desde: string; hasta: string; nombre: string; minutos: number };
type Recorrido = {
  hitos: Hito[];
  tramos: TramoRecorrido[];
  total_minutos: number;
  pendientes: string[];
  inicio_previsto_cirugia?: string | null;
  retraso_inicio_cirugia_min: number | null;
};
type Reporte = {
  id: string;
  paciente: string;
  servicio: string;
  estado: string;
  abierto_en: string;
  cerrado_en: string | null;
  version_lectura: boolean;
  tramos: TramoReporte[];
  recorrido?: Recorrido;
};

function mediana(valores: number[]) {
  if (!valores.length) return 0;
  const orden = [...valores].sort((a, b) => a - b);
  const mitad = Math.floor(orden.length / 2);
  return orden.length % 2 ? orden[mitad] : (orden[mitad - 1] + orden[mitad]) / 2;
}

export default function Episodio({ params }: { params: { id: string } }) {
  const [reporte, setReporte] = useState<Reporte | null>(null);
  const [error, setError] = useState("");
  const [resaltado, setResaltado] = useState<[number, number] | null>(null);
  const pista = useRef<HTMLDivElement>(null);

  const cargar = useCallback(() => {
    pedir<Reporte>(`/api/reporte/${params.id}`)
      .then((datos) => {
        setReporte(datos);
        setError("");
      })
      .catch(() => setError("No se encontró este episodio."));
  }, [params.id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  useFlujo((mensaje) => {
    if (mensaje.episodio_id === params.id) cargar();
  });

  const recorrido = reporte?.recorrido;
  const umbral = useMemo(() => mediana((recorrido?.tramos || []).map((t) => t.minutos)) * 1.5, [recorrido]);

  if (error) return <main className="p-6"><Aviso tono="error">{error}</Aviso></main>;
  if (!reporte) {
    return (
      <main className="p-6 flex flex-col gap-6" aria-busy="true">
        <div className="skeleton h-40 rounded-lg" />
        <div className="skeleton h-48 rounded-lg" />
      </main>
    );
  }

  const hitos = recorrido?.hitos || [];
  const tramoHacia = new Map((recorrido?.tramos || []).map((t) => [t.hasta, t]));
  const cerrado = reporte.estado === "cerrado";
  const retraso = recorrido?.retraso_inicio_cirugia_min ?? null;
  const pendientes = recorrido?.pendientes || [];

  function desplazar(sentido: 1 | -1) {
    pista.current?.scrollBy({ left: sentido * 360, behavior: "smooth" });
  }

  function dentro(iso: string) {
    if (!resaltado) return false;
    const t = new Date(iso).getTime();
    return t >= resaltado[0] && t <= resaltado[1];
  }

  return (
    <main className="p-6 flex flex-col gap-6">
      <section aria-label="Resumen del episodio" className="entra-cascada cabecera-gradiente border border-border rounded-lg p-6 mh-sombra">
        <div className="flex flex-wrap items-center justify-between gap-6">
          <div className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center gap-3">
              <span className="font-mono text-mono-md px-3 py-1 rounded-full bg-surface border border-border text-azul-oscuro tabular-nums">{reporte.id}</span>
              <span className="font-label text-label-sm px-3 py-1 rounded-full bg-surface border border-border text-text-secondary">{legible(reporte.servicio)}</span>
              <span className={`inline-flex items-center gap-1.5 font-label text-label-sm px-3 py-1 rounded-full border ${cerrado ? "bg-surface-soft text-text-secondary border-border" : "bg-turquesa-tinte text-on-turquesa-tinte border-turquesa"}`}>
                <span className={`w-2 h-2 rounded-full ${cerrado ? "bg-gris" : "bg-turquesa respira-vivo"}`} aria-hidden="true" />
                {cerrado ? "Cerrado · versión de lectura" : legible(reporte.estado)}
              </span>
            </div>
            <h1 className="font-display text-display-lg-mobile text-azul-oscuro text-balance">{reporte.paciente}</h1>
            <p className="font-body text-body-md text-text-secondary">
              Abierto {hora(reporte.abierto_en)}
              {reporte.cerrado_en ? ` · cerrado ${hora(reporte.cerrado_en)}` : ""}
              {recorrido?.inicio_previsto_cirugia ? ` · cirugía programada ${hora(recorrido.inicio_previsto_cirugia)}` : ""}
            </p>
          </div>
          <div className="grid grid-cols-3 gap-4 shrink-0">
            <Cifra etiqueta="Duración total" valor={recorrido ? duracion(recorrido.total_minutos) : "—"} />
            <Cifra
              etiqueta="Inicio de cirugía"
              valor={retraso === null ? "—" : `${retraso > 0 ? "+" : ""}${Math.round(retraso)} min`}
              tono={retraso !== null && retraso > 0 ? "ambar" : "normal"}
            />
            <Cifra etiqueta="Hitos pendientes" valor={String(pendientes.length)} tono="turquesa" />
          </div>
        </div>
      </section>

      <section aria-label="Línea de tiempo de los hitos" className="entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-col gap-1">
            <Eyebrow>Recorrido · {hitos.length + pendientes.length} hitos</Eyebrow>
            <h2 className="font-headline text-headline-md text-azul-oscuro">Trazabilidad desde la portería hasta la salida</h2>
          </div>
          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center gap-4 text-label-sm font-label text-text-secondary pr-2">
              <span className="inline-flex items-center gap-1.5"><span className="w-3 h-1 rounded-full bg-turquesa inline-block" />Tramo esperado</span>
              <span className="inline-flex items-center gap-1.5" title="Más de 1,5 veces la mediana de los tramos de este episodio"><span className="w-3 h-1.5 rounded-full bg-ambar inline-block" />Tramo largo</span>
            </div>
            <button type="button" onClick={() => desplazar(-1)} aria-label="Desplazar a la izquierda" className="focus-ring w-9 h-9 rounded-full bg-surface-soft border border-border text-azul-oscuro inline-flex items-center justify-center hover:border-turquesa">
              <Icono nombre="izquierda" className="w-4 h-4" />
            </button>
            <button type="button" onClick={() => desplazar(1)} aria-label="Desplazar a la derecha" className="focus-ring w-9 h-9 rounded-full bg-surface-soft border border-border text-azul-oscuro inline-flex items-center justify-center hover:border-turquesa">
              <Icono nombre="derecha" className="w-4 h-4" />
            </button>
          </div>
        </div>
        {hitos.length === 0 && pendientes.length === 0 ? (
          <p className="font-body text-body-md text-text-secondary">Este episodio todavía no tiene hitos registrados.</p>
        ) : (
          <div ref={pista} className="timeline-scroll overflow-x-auto pb-4 pt-10 scroll-smooth">
            <div className="inline-flex items-start min-w-max px-2">
              {hitos.map((hito, indice) => {
                const tramo = tramoHacia.get(hito.codigo);
                const largo = tramo ? tramo.minutos > umbral && umbral > 0 : false;
                const anterior = hitos[indice - 1];
                return (
                  <div key={hito.codigo} className="inline-flex items-start">
                    {tramo && anterior && (
                      <button
                        type="button"
                        aria-label={`Tramo ${tramo.nombre}: ${duracion(tramo.minutos)}`}
                        onMouseEnter={() => setResaltado([new Date(anterior.ocurrido_en).getTime(), new Date(hito.ocurrido_en).getTime()])}
                        onFocus={() => setResaltado([new Date(anterior.ocurrido_en).getTime(), new Date(hito.ocurrido_en).getTime()])}
                        onMouseLeave={() => setResaltado(null)}
                        onBlur={() => setResaltado(null)}
                        className="focus-ring flex flex-col items-center gap-1.5 pt-3 px-1 w-24 shrink-0"
                      >
                        <span className={`w-full rounded-full block ${largo ? "bg-ambar h-1.5" : "bg-turquesa h-1"}`} />
                        <span className={`px-2 py-0.5 rounded-full font-mono text-label-sm tabular-nums whitespace-nowrap ${largo ? "bg-ambar-tinte border border-ambar text-on-ambar-tinte" : "bg-turquesa-tinte text-on-turquesa-tinte"}`}>
                          {duracion(tramo.minutos)}
                        </span>
                      </button>
                    )}
                    <NodoHito nombre={hito.nombre} hora={hora(hito.ocurrido_en)} completado indice={indice}
                      detalle={hito.automatico ? `Automático · ${hito.canal} · ${Math.round(hito.confianza * 100)} %` : `Manual · ${hito.autor}`}
                      automatico={hito.automatico} />
                  </div>
                );
              })}
              {pendientes.map((codigo) => (
                <div key={codigo} className="inline-flex items-start">
                  <span className="flex flex-col items-center gap-1.5 pt-3 px-1 w-24 shrink-0">
                    <span className="w-full rounded-full block bg-gris h-1" />
                    <span className="px-2 py-0.5 rounded-full bg-surface-soft border border-border font-mono text-label-sm text-text-secondary whitespace-nowrap">En espera</span>
                  </span>
                  <NodoHito nombre={legible(codigo)} hora="Pendiente" completado={false} indice={0} />
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      <section aria-label="Reporte vivo del episodio" className="entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-5">
        <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-border">
          <div className="flex flex-col gap-1">
            <Eyebrow>Reporte vivo</Eyebrow>
            <h2 className="font-headline text-headline-md text-azul-oscuro">Bitácora cronológica de hechos, estimaciones y decisiones</h2>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-label-sm font-label">
            <span className="px-3 py-1 rounded-full bg-surface-soft border border-border text-text-primary">Hecho registrado</span>
            <span className="px-3 py-1 rounded-full bg-azul-tinte text-on-azul-tinte">Anotación de inteligencia · estimación</span>
            <span className="px-3 py-1 rounded-full bg-turquesa-tinte text-on-turquesa-tinte">Decisión humana</span>
          </div>
        </div>
        <div className="flex flex-col gap-3">
          {reporte.tramos.map((tramo) => {
            const foco = dentro(tramo.ocurrido_en) ? "ring-2 ring-turquesa" : "";
            if (tramo.clase === "anotacion") {
              return (
                <article key={tramo.orden} className={`rounded-md border border-azul-medio bg-azul-tinte p-4 flex items-start gap-4 transition-shadow ${foco}`}>
                  <time className="font-mono text-mono-md text-on-azul-tinte tabular-nums shrink-0 pt-0.5">{hora(tramo.ocurrido_en)}</time>
                  <div className="flex-1 flex flex-col gap-1.5">
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-0.5 rounded-full bg-surface text-on-azul-tinte font-label text-label-sm">estimación</span>
                      <span className="font-label text-label-sm text-on-azul-tinte">Anotación de inteligencia</span>
                    </div>
                    <p className="font-body text-body-md text-on-azul-tinte text-pretty">{tramo.texto}</p>
                  </div>
                </article>
              );
            }
            if (tramo.clase === "decision") {
              return (
                <article key={tramo.orden} className={`rounded-md border border-turquesa bg-turquesa-tinte p-4 flex items-start gap-4 transition-shadow ${foco}`}>
                  <time className="font-mono text-mono-md text-on-turquesa-tinte tabular-nums shrink-0 pt-0.5">{hora(tramo.ocurrido_en)}</time>
                  <div className="flex-1 flex flex-col gap-1">
                    <span className="font-label text-label-sm text-on-turquesa-tinte">Decisión humana · {tramo.autor}</span>
                    <p className="font-body text-body-md text-text-primary text-pretty">{tramo.texto}</p>
                  </div>
                </article>
              );
            }
            return (
              <article key={tramo.orden} className={`rounded-md border border-border bg-surface p-4 flex items-start gap-4 transition-shadow ${foco}`}>
                <time className="font-mono text-mono-md text-text-secondary tabular-nums shrink-0 pt-0.5">{hora(tramo.ocurrido_en)}</time>
                <div className="flex-1 flex flex-col gap-1">
                  <span className="font-label text-label-sm text-text-secondary">{tramo.autor}</span>
                  <p className="font-body text-body-md text-text-primary text-pretty">{tramo.texto}</p>
                </div>
              </article>
            );
          })}
          {reporte.tramos.length === 0 && <p className="font-body text-body-md text-text-secondary">El reporte se llena a medida que ocurren los hechos.</p>}
        </div>
        <Link href="/control/recorridos" className="focus-ring self-start font-label text-label-sm text-on-turquesa-tinte underline">Ver otros recorridos</Link>
      </section>
    </main>
  );
}

function Cifra({ etiqueta, valor, tono = "normal" }: { etiqueta: string; valor: string; tono?: "normal" | "ambar" | "turquesa" }) {
  const caja = tono === "ambar" ? "bg-ambar-tinte border-ambar" : "bg-surface border-border";
  const texto = tono === "ambar" ? "text-on-ambar-tinte" : tono === "turquesa" ? "text-on-turquesa-tinte" : "text-azul-oscuro";
  return (
    <div className={`border rounded-md px-5 py-4 flex flex-col gap-1 ${caja}`}>
      <span className={`font-label text-label-sm ${tono === "ambar" ? "text-on-ambar-tinte" : "text-text-secondary"}`}>{etiqueta}</span>
      <span className={`font-display text-headline-md md:text-headline-lg tabular-nums whitespace-nowrap ${texto}`}>{valor}</span>
    </div>
  );
}

function NodoHito({ nombre, hora: momento, completado, detalle, automatico, indice }: {
  nombre: string;
  hora: string;
  completado: boolean;
  detalle?: string;
  automatico?: boolean;
  indice: number;
}) {
  return (
    <div className="flex flex-col items-center gap-2 w-28 shrink-0 relative">
      <div
        className={completado
          ? "entra-cascada w-11 h-11 rounded-full bg-turquesa text-surface inline-flex items-center justify-center"
          : "w-11 h-11 rounded-full bg-surface border-2 border-dashed border-gris text-text-secondary inline-flex items-center justify-center"}
        style={completado ? { animationDelay: `${Math.min(indice, 15) * 40}ms` } : undefined}
      >
        <Icono nombre={completado ? "check" : "reloj"} className="w-5 h-5" />
      </div>
      {detalle && (
        <div className="hito-badge-wrap relative -mt-3.5 z-10">
          <button type="button" aria-label={detalle} className="focus-ring w-6 h-6 rounded-full bg-surface border border-border inline-flex items-center justify-center shadow-sm">
            <Icono nombre={automatico ? "antena" : "mano"} className={`w-3.5 h-3.5 ${automatico ? "text-on-turquesa-tinte" : "text-azul-medio"}`} />
          </button>
          <span className="hito-tooltip absolute left-1/2 -translate-x-1/2 bottom-8 px-2.5 py-1 rounded-sm bg-azul-oscuro text-on-azul-oscuro font-mono text-label-sm whitespace-nowrap z-30">{detalle}</span>
        </div>
      )}
      <div className="flex flex-col items-center text-center gap-0.5">
        <span className="font-label text-label-sm text-azul-oscuro leading-snug">{nombre}</span>
        <span className="font-mono text-label-sm text-text-secondary tabular-nums">{momento}</span>
      </div>
    </div>
  );
}
