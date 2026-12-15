"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Icono } from "../../../../../components/Icono";
import { Aviso, Boton, Eyebrow } from "../../../../../components/ui";
import { API, ErrorApi, pedir } from "../../../../../lib/api";
import { CELDA, fechaHora, legible, PUNTO, tonoEstado } from "../../../../../lib/formato";

type FichaPaciente = {
  paciente: { id: string; alias: string; identificador: string };
  gemelo: {
    recurso_id: string;
    estado: string;
    version: number;
    episodio_id: string | null;
    actualizado_en: string | null;
    cama_id: string | null;
  };
  episodios: {
    id: string;
    servicio: string;
    estado: string;
    motivo_operativo: string | null;
    abierto_en: string;
    cerrado_en: string | null;
    cama: string | null;
  }[];
  tratamientos: { id: string; episodio_id: string; nombre: string; detalle: string; autor: string; ocurrido_en: string }[];
  procedimientos: { id: string; episodio_id: string; nombre: string; detalle: string; autor: string; ocurrido_en: string }[];
  eventos: {
    id: string;
    episodio_id: string;
    ocurrido_en: string;
    autor: string;
    accion: string;
    resultado: string;
    estado_anterior: string | null;
    estado_nuevo: string | null;
    fuente: string;
    rfid_confirmada: boolean;
    texto: string;
  }[];
  hitos: { episodio_id: string; codigo: string; nombre: string; ocurrido_en: string; autor: string }[];
};

export default function GemeloPaciente({ params }: { params: { id: string } }) {
  const [ficha, setFicha] = useState<FichaPaciente | null>(null);
  const [error, setError] = useState("");
  const [bajando, setBajando] = useState(false);

  const cargar = useCallback(() => {
    pedir<FichaPaciente>(`/api/pacientes/${params.id}`)
      .then(setFicha)
      .catch(() => setError("No se pudo abrir el gemelo de este paciente."));
  }, [params.id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function descargar() {
    if (!ficha) return;
    setBajando(true);
    setError("");
    try {
      const respuesta = await fetch(`${API}/api/pacientes/${ficha.paciente.id}/historia.pdf`, { cache: "no-store" });
      if (!respuesta.ok) throw new ErrorApi("No se pudo generar la historia clínica.");
      const blob = await respuesta.blob();
      const url = URL.createObjectURL(blob);
      const enlace = document.createElement("a");
      enlace.href = url;
      enlace.download = `historia-clinica-${ficha.paciente.identificador}.pdf`;
      enlace.click();
      URL.revokeObjectURL(url);
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo descargar la historia clínica.");
    } finally {
      setBajando(false);
    }
  }

  if (error && !ficha) return <main className="p-6"><Aviso tono="error">{error}</Aviso></main>;
  if (!ficha) {
    return (
      <main className="p-6 max-w-5xl mx-auto flex flex-col gap-4" aria-busy="true">
        <div className="skeleton h-24 rounded-lg" />
        <div className="skeleton h-48 rounded-lg" />
      </main>
    );
  }

  const tono = tonoEstado(ficha.gemelo.estado);
  const episodioActual = ficha.episodios[ficha.episodios.length - 1];

  return (
    <main className="p-6 max-w-6xl mx-auto w-full flex flex-col gap-6">
      {error && <Aviso tono="error">{error}</Aviso>}
      <section className="entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-5">
        <header className="flex flex-wrap items-start justify-between gap-3 pb-5 border-b border-border">
          <div className="flex flex-col gap-2 min-w-0">
            <Eyebrow>Gemelo del paciente · {ficha.paciente.identificador}</Eyebrow>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="font-display text-headline-lg text-azul-oscuro">{ficha.paciente.alias}</h1>
              <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full border font-label text-label-sm whitespace-nowrap ${CELDA[tono]}`}>
                <span className={`w-2 h-2 rounded-full ${PUNTO[tono]}`} />
                {legible(ficha.gemelo.estado)}
              </span>
            </div>
            <div className="flex items-center gap-2 font-mono text-label-sm text-text-secondary tabular-nums">
              <span className="px-2 py-0.5 rounded-sm bg-surface-soft border border-border text-azul-oscuro">v{ficha.gemelo.version}</span>
              <span>·</span>
              <span>Actualizado {fechaHora(ficha.gemelo.actualizado_en)}</span>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Boton onClick={() => void descargar()} disabled={bajando}>
              {bajando ? "Generando PDF…" : "Descargar historia clínica (PDF)"}
            </Boton>
            <Link href="/control/gemelos" className="focus-ring inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-surface-soft border border-border text-azul-oscuro font-label text-label-sm hover:border-turquesa">
              <Icono nombre="izquierda" className="w-4 h-4" /> Volver a gemelos
            </Link>
          </div>
        </header>

        <section aria-label="Estado vivo" className="bg-surface-soft border border-border rounded-lg p-4 grid grid-cols-1 md:grid-cols-3 gap-4">
          <Dato etiqueta="Identificador" valor={ficha.paciente.identificador} mono />
          <Dato etiqueta="Episodio actual" valor={episodioActual?.id || "Sin episodio"} mono />
          <Dato etiqueta="Cama" valor={episodioActual?.cama || "Sin cama asignada"} />
          <Dato etiqueta="Servicio" valor={legible(episodioActual?.servicio) || "—"} />
          <Dato etiqueta="Estado del episodio" valor={legible(episodioActual?.estado) || "—"} />
          <Dato etiqueta="Motivo operativo" valor={episodioActual?.motivo_operativo || "—"} />
        </section>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Lista
          titulo="Tratamientos"
          vacio="Sin tratamientos registrados."
          filas={ficha.tratamientos.map((fila) => ({
            id: fila.id,
            titulo: fila.nombre,
            detalle: `${fechaHora(fila.ocurrido_en)} · ${fila.autor}${fila.detalle ? ` · ${fila.detalle}` : ""}`,
          }))}
        />
        <Lista
          titulo="Procedimientos"
          vacio="Sin procedimientos registrados."
          filas={ficha.procedimientos.map((fila) => ({
            id: fila.id,
            titulo: fila.nombre,
            detalle: `${fechaHora(fila.ocurrido_en)} · ${fila.autor}${fila.detalle ? ` · ${fila.detalle}` : ""}`,
          }))}
        />
      </div>

      <section aria-label="Episodios" className="entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-3">
        <Eyebrow>Episodios</Eyebrow>
        {ficha.episodios.length === 0 ? (
          <p className="font-body text-body-md text-text-secondary">Sin episodios registrados.</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {ficha.episodios.map((episodio) => (
              <li key={episodio.id} className="rounded-md border border-border bg-surface-soft p-3 flex flex-wrap items-center justify-between gap-2">
                <Link href={`/control/episodio/${episodio.id}`} className="focus-ring font-mono text-mono-md text-azul-oscuro underline-offset-4 hover:underline">
                  {episodio.id}
                </Link>
                <span className="font-label text-label-sm text-text-secondary">
                  {legible(episodio.servicio)} · {legible(episodio.estado)} · {fechaHora(episodio.abierto_en)}
                  {episodio.cerrado_en ? ` → ${fechaHora(episodio.cerrado_en)}` : ""}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <section aria-label="Eventos" className="lg:col-span-7 entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-3">
          <Eyebrow>Eventos</Eyebrow>
          <ol className="relative border-l-2 border-border ml-2.5 pl-5 flex flex-col gap-4">
            {ficha.eventos.map((hecho) => {
              const rechazado = hecho.resultado === "rechazado";
              return (
                <li key={hecho.id} className="relative">
                  <span className={`absolute -left-[27px] top-1 w-3 h-3 rounded-full ring-4 ring-surface ${rechazado ? "bg-coral" : "bg-turquesa"}`} aria-hidden="true" />
                  <div className={`rounded-md p-3 flex flex-col gap-1 border ${rechazado ? "bg-coral-tinte border-dashed border-coral" : "bg-surface-soft border-border"}`}>
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-label-sm tabular-nums text-azul-oscuro">{fechaHora(hecho.ocurrido_en)} · {hecho.autor}</span>
                      <span className="font-label text-label-sm text-on-turquesa-tinte">{rechazado ? "Rechazado" : "Aplicado"}</span>
                    </div>
                    <span className="font-label text-label-sm text-text-primary">
                      {legible(hecho.accion)} · {legible(hecho.estado_anterior) || "—"} → {legible(hecho.estado_nuevo) || "—"}
                    </span>
                    {hecho.texto && <span className="font-body text-label-sm text-text-secondary">{hecho.texto}</span>}
                    <span className="font-body text-label-sm text-text-secondary">
                      Fuente: {legible(hecho.fuente)}
                      {hecho.rfid_confirmada ? " · Confirmada con credencial RFID" : ""}
                    </span>
                  </div>
                </li>
              );
            })}
            {ficha.eventos.length === 0 && <li className="font-body text-body-md text-text-secondary">Sin eventos registrados.</li>}
          </ol>
        </section>

        <section aria-label="Hitos" className="lg:col-span-5 entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-3">
          <Eyebrow>Hitos del recorrido</Eyebrow>
          <ol className="flex flex-col gap-2">
            {ficha.hitos.map((hito) => (
              <li key={`${hito.episodio_id}-${hito.codigo}-${hito.ocurrido_en}`} className="rounded-md border border-border bg-surface-soft p-3 flex flex-col gap-1">
                <span className="font-label text-label-sm text-azul-oscuro">{legible(hito.nombre)}</span>
                <span className="font-mono text-label-sm text-text-secondary">{fechaHora(hito.ocurrido_en)} · {hito.autor}</span>
              </li>
            ))}
            {ficha.hitos.length === 0 && <li className="font-body text-body-md text-text-secondary">Sin hitos registrados.</li>}
          </ol>
        </section>
      </div>
    </main>
  );
}

function Dato({ etiqueta, valor, mono = false }: { etiqueta: string; valor: string; mono?: boolean }) {
  return (
    <div className="flex flex-col gap-1">
      <span className="font-label text-label-sm text-text-secondary">{etiqueta}</span>
      <span className={mono ? "font-mono text-mono-md text-azul-oscuro" : "font-label text-label-lg text-azul-oscuro"}>{valor}</span>
    </div>
  );
}

function Lista({ titulo, vacio, filas }: { titulo: string; vacio: string; filas: { id: string; titulo: string; detalle: string }[] }) {
  return (
    <section aria-label={titulo} className="entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-3">
      <Eyebrow>{titulo}</Eyebrow>
      {filas.length === 0 ? (
        <p className="font-body text-body-md text-text-secondary">{vacio}</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {filas.map((fila) => (
            <li key={fila.id} className="rounded-md border border-border bg-surface-soft p-3 flex flex-col gap-1">
              <span className="font-label text-label-lg text-azul-oscuro">{fila.titulo}</span>
              <span className="font-body text-label-sm text-text-secondary">{fila.detalle}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
