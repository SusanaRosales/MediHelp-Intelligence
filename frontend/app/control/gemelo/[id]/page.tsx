"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Icono } from "../../../../components/Icono";
import { Aviso, Boton, CAMPO, Eyebrow } from "../../../../components/ui";
import { ErrorApi, pedir } from "../../../../lib/api";
import { CELDA, fechaHora, hora, legible, PUNTO, tonoEstado } from "../../../../lib/formato";
import { leerSesion } from "../../../../lib/sesion";

type Ficha = {
  recurso_id: string;
  codigo: string;
  nombre: string;
  tipo: string;
  area: string | null;
  piso: number | null;
  habitacion: string | null;
  tipo_cama: string | null;
  estado: string;
  estado_nombre: string;
  version: number;
  actualizado_en: string;
  paciente: string | null;
  paciente_id?: string | null;
  episodio_id: string | null;
  ocupada_desde: string | null;
  disponible_estimada: string | null;
  estimacion: boolean;
  restricciones: {
    contingencia: boolean;
    contingencia_abierta: boolean;
    exige_inspeccion: boolean;
    prioridad_limpieza: number;
    mantenimiento: string | null;
    activa: boolean;
  };
  historial: {
    hora: string;
    autor: string;
    accion: string;
    estado_anterior: string | null;
    estado_nuevo: string | null;
    fuente: string;
    resultado?: string;
  }[];
};

type AccionTurno = { accion: string; titulo: string; critica: boolean; variante: "primario" | "secundario" | "peligro" };

// Acciones que la torre puede pedir según el tipo y el estado del gemelo. El motor decide si la persona tiene permiso.
function accionesPara(tipo: string, estado: string): AccionTurno[] {
  const lista: AccionTurno[] = [];
  if (tipo === "cama") {
    if (estado === "disponible") {
      lista.push({ accion: "bloquear_cama", titulo: "Bloquear cama", critica: true, variante: "peligro" });
      lista.push({ accion: "iniciar_mantenimiento", titulo: "Iniciar mantenimiento", critica: true, variante: "secundario" });
    }
    if (estado === "bloqueada") lista.push({ accion: "desbloquear_cama", titulo: "Desbloquear cama", critica: false, variante: "primario" });
    if (estado === "reservada") lista.push({ accion: "liberar_reserva", titulo: "Liberar reserva", critica: false, variante: "primario" });
    if (estado === "en_mantenimiento") lista.push({ accion: "cerrar_mantenimiento", titulo: "Cerrar mantenimiento", critica: false, variante: "primario" });
    if (estado === "pendiente_limpieza" || estado === "ocupada") lista.push({ accion: "priorizar_limpieza", titulo: "Priorizar limpieza", critica: false, variante: "secundario" });
  } else if (tipo === "quirofano" || tipo === "equipo") {
    if (estado === "disponible" || (tipo === "equipo" && estado === "asignado")) {
      lista.push({ accion: "iniciar_mantenimiento", titulo: "Iniciar mantenimiento", critica: true, variante: "peligro" });
    }
    if (estado === "en_mantenimiento") lista.push({ accion: "cerrar_mantenimiento", titulo: "Cerrar mantenimiento", critica: false, variante: "primario" });
  }
  return lista;
}

export default function Gemelo({ params }: { params: { id: string } }) {
  const router = useRouter();
  const [ficha, setFicha] = useState<Ficha | null>(null);
  const [error, setError] = useState("");
  const [pendiente, setPendiente] = useState<AccionTurno | null>(null);
  const [rfid, setRfid] = useState("");
  const [resultado, setResultado] = useState<{ ok: boolean; texto: string } | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [cambio, setCambio] = useState(false);

  const cargar = useCallback(() => {
    const sesion = leerSesion();
    const qs = sesion ? `?persona_id=${sesion.personaId}` : "";
    pedir<Ficha>(`/api/torre/recurso/${params.id}${qs}`)
      .then(setFicha)
      .catch(() => setError("No se pudo abrir este gemelo."));
  }, [params.id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  useEffect(() => {
    if (ficha?.tipo === "paciente") {
      const id = ficha.paciente_id || params.id.replace(/^rec-pac-/, "");
      router.replace(`/control/gemelo/paciente/${id}`);
    }
  }, [ficha, params.id, router]);

  async function ejecutar(item: AccionTurno) {
    const sesion = leerSesion();
    if (!sesion || !ficha) {
      setResultado({ ok: false, texto: "Identifíquese en un puesto con su credencial para registrar acciones." });
      return;
    }
    setEnviando(true);
    try {
      const respuesta = await pedir<{ resultado: string; motivo?: string }>(
        "/api/acciones",
        {
          method: "POST",
          body: JSON.stringify({
            solicitud_id: crypto.randomUUID().replace(/-/g, ""),
            hospital_id: "hosp-demo",
            persona_id: sesion.personaId,
            accion: item.accion,
            dispositivo_id: sesion.dispositivoId || "torre-muro",
            fuente: "torre",
            recurso_id: ficha.recurso_id,
            episodio_id: ficha.episodio_id,
            version_esperada: ficha.version,
            confirmada: true,
            confirmacion_rfid: rfid.trim() || null,
          }),
        },
        sesion.pase,
      );
      if (respuesta.resultado === "rechazado") {
        setResultado({ ok: false, texto: `Acción rechazada: ${respuesta.motivo || "el motor no la aplicó."}` });
      } else {
        setResultado({ ok: true, texto: `${item.titulo}: quedó registrada a nombre de ${sesion.nombre}.` });
        setCambio(true);
        window.setTimeout(() => setCambio(false), 1400);
        cargar();
      }
    } catch (exc) {
      setResultado({ ok: false, texto: exc instanceof ErrorApi ? exc.message : "No se pudo registrar." });
    } finally {
      setEnviando(false);
      setPendiente(null);
      setRfid("");
    }
  }

  if (error) return <main className="p-6"><Aviso tono="error">{error}</Aviso></main>;
  if (!ficha) {
    return (
      <main className="p-6 max-w-5xl mx-auto flex flex-col gap-4" aria-busy="true">
        <div className="skeleton h-24 rounded-lg" />
        <div className="skeleton h-48 rounded-lg" />
      </main>
    );
  }

  const tono = tonoEstado(ficha.estado);
  const acciones = accionesPara(ficha.tipo, ficha.estado);
  const r = ficha.restricciones;

  return (
    <main className="p-6 max-w-6xl mx-auto w-full grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      <div className="lg:col-span-7 flex flex-col gap-6">
        <section className="entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-6">
          <header className="flex flex-wrap items-start justify-between gap-3 pb-5 border-b border-border">
            <div className="flex flex-col gap-2 min-w-0">
              <Eyebrow>{legible(ficha.tipo)} · {ficha.nombre}</Eyebrow>
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="font-mono text-headline-lg text-azul-oscuro tabular-nums whitespace-nowrap">{ficha.codigo}</h1>
                <span className={`onda-cambio ${cambio ? "activa" : ""} inline-flex items-center gap-1.5 px-3 py-1 rounded-full border font-label text-label-sm whitespace-nowrap ${CELDA[tono]}`}>
                  <span className={`w-2 h-2 rounded-full ${PUNTO[tono]}`} />
                  {ficha.estado_nombre}
                </span>
              </div>
              <div className="flex items-center gap-2 font-mono text-label-sm text-text-secondary tabular-nums">
                <span className="px-2 py-0.5 rounded-sm bg-surface-soft border border-border text-azul-oscuro">v{ficha.version}</span>
                <span>·</span>
                <span>Actualizado {fechaHora(ficha.actualizado_en)}</span>
              </div>
            </div>
            <Link href="/control" className="focus-ring inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-surface-soft border border-border text-azul-oscuro font-label text-label-sm hover:border-turquesa">
              <Icono nombre="izquierda" className="w-4 h-4" /> Volver a la torre
            </Link>
          </header>

          <section aria-label="Datos del recurso" className="bg-surface-soft border border-border rounded-lg p-4 flex flex-col gap-3">
            <Par etiqueta="Área y habitación" valor={`${ficha.area || "Sin área"}${ficha.piso ? `, piso ${ficha.piso}` : ""}${ficha.habitacion ? ` · Hab. ${ficha.habitacion}` : ""}`} />
            {ficha.tipo_cama && <Par etiqueta="Tipo de cama" valor={legible(ficha.tipo_cama)} />}
            <div className="flex items-center justify-between gap-3 pt-2 border-t border-border">
              <span className="font-label text-label-sm text-text-secondary">Paciente</span>
              {ficha.paciente ? (
                <span className="font-label text-label-lg text-azul-oscuro truncate">{ficha.paciente}</span>
              ) : (
                <span className="inline-flex items-center gap-1.5 font-label text-label-lg text-text-secondary">
                  <Icono nombre="candado" className="w-4 h-4" />
                  {ficha.episodio_id ? "Paciente reservado" : "Sin paciente"}
                </span>
              )}
            </div>
            <Par etiqueta="Ocupada desde" valor={hora(ficha.ocupada_desde)} mono />
            <div className="flex items-center justify-between gap-4 pt-2 border-t border-border">
              <span className="font-label text-label-sm text-text-secondary">Disponibilidad estimada</span>
              <div className="flex items-center gap-2">
                <span className="font-mono text-mono-md text-azul-oscuro tabular-nums">{ficha.estimacion ? hora(ficha.disponible_estimada) : "—"}</span>
                {ficha.estimacion && <span className="px-2 py-0.5 rounded-full bg-turquesa-tinte text-on-turquesa-tinte font-label text-label-sm">estimación</span>}
              </div>
            </div>
            {ficha.episodio_id && (
              <div className="flex items-center justify-between gap-4 pt-2 border-t border-border">
                <span className="font-label text-label-sm text-text-secondary">Episodio</span>
                <Link href={`/control/episodio/${ficha.episodio_id}`} className="focus-ring font-mono text-mono-md text-on-turquesa-tinte underline">
                  {ficha.episodio_id} · ver recorrido
                </Link>
              </div>
            )}
          </section>

          <section aria-label="Restricciones operativas" className="flex flex-col gap-2">
            <Eyebrow>Restricciones</Eyebrow>
            <div className="flex flex-wrap gap-2">
              <Chip tono={r.activa ? "turquesa" : "coral"}>{r.activa ? "Activo" : "Inactivo"}</Chip>
              {r.exige_inspeccion && <Chip tono="ambar">Inspección exigida</Chip>}
              {r.prioridad_limpieza > 0 && <Chip tono="turquesa">Prioridad de limpieza {r.prioridad_limpieza}</Chip>}
              {r.contingencia && <Chip tono="ambar">Contingencia {r.contingencia_abierta ? "abierta" : "cerrada"}</Chip>}
              {r.mantenimiento && <Chip tono="gris">Mantenimiento: {r.mantenimiento}</Chip>}
              {!r.exige_inspeccion && !r.prioridad_limpieza && !r.contingencia && !r.mantenimiento && <Chip tono="gris">Sin restricciones</Chip>}
            </div>
          </section>

          <section aria-label="Acciones del turno" className="flex flex-col gap-3">
            <Eyebrow>Acciones del turno</Eyebrow>
            {acciones.length ? (
              <div className="flex flex-wrap gap-2">
                {acciones.map((item) => (
                  <Boton
                    key={item.accion}
                    variante={item.variante}
                    disabled={enviando}
                    onClick={() => {
                      setResultado(null);
                      if (item.critica) setPendiente(item);
                      else void ejecutar(item);
                    }}
                  >
                    {item.titulo}
                  </Boton>
                ))}
              </div>
            ) : (
              <p className="font-body text-body-md text-text-secondary">En este estado la torre no tiene acciones directas. Las registra la estación del área.</p>
            )}
            {pendiente && (
              <div className="bg-ambar-tinte border border-ambar rounded-lg p-4 flex flex-col gap-3">
                <div className="flex flex-col gap-1">
                  <span className="font-label text-label-lg text-azul-oscuro">Confirmar: {pendiente.titulo.toLowerCase()} {ficha.codigo}</span>
                  <span className="font-body text-label-sm text-on-ambar-tinte">Es una acción crítica. Si la institución exige credencial, escríbala o acérquela.</span>
                </div>
                <input value={rfid} onChange={(e) => setRfid(e.target.value)} placeholder="Credencial RFID (opcional)" className={`${CAMPO} bg-surface font-mono`} />
                <div className="flex items-center gap-2">
                  <Boton variante="peligro" disabled={enviando} onClick={() => ejecutar(pendiente)}>Confirmar</Boton>
                  <Boton variante="secundario" onClick={() => setPendiente(null)}>Cancelar</Boton>
                </div>
              </div>
            )}
            {resultado && (
              <Aviso tono={resultado.ok ? "ok" : "error"}>
                <span className="inline-flex items-center gap-2">
                  {resultado.ok && <Icono nombre="check" className="w-4 h-4 check-dibujado" grosor={2.25} />}
                  {resultado.texto}
                </span>
              </Aviso>
            )}
          </section>
        </section>
      </div>

      <section aria-label="Historial de eventos" className="lg:col-span-5 entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-3">
        <Eyebrow>Historial del recurso</Eyebrow>
        <ol className="relative border-l-2 border-border ml-2.5 pl-5 flex flex-col gap-4">
          {ficha.historial.map((hecho, indice) => {
            const rechazado = hecho.resultado === "rechazado";
            return (
              <li key={`${hecho.hora}-${indice}`} className="entra-cascada relative" style={{ animationDelay: `${Math.min(indice, 12) * 40}ms` }}>
                <span className={`absolute -left-[27px] top-1 w-3 h-3 rounded-full ring-4 ring-surface ${rechazado ? "bg-coral" : "bg-turquesa"}`} aria-hidden="true" />
                <div className={`rounded-md p-3 flex flex-col gap-1 border ${rechazado ? "bg-coral-tinte border-dashed border-coral" : "bg-surface-soft border-border"}`}>
                  <div className="flex items-center justify-between gap-2">
                    <span className={`font-mono text-label-sm tabular-nums ${rechazado ? "text-on-coral-tinte" : "text-azul-oscuro"}`}>{fechaHora(hecho.hora)} · {hecho.autor}</span>
                    <span className={`font-label text-label-sm ${rechazado ? "text-on-coral-tinte" : "text-on-turquesa-tinte"}`}>{rechazado ? "Rechazado" : "Aplicado"}</span>
                  </div>
                  <span className="font-label text-label-sm text-text-primary">
                    {legible(hecho.accion)} · {legible(hecho.estado_anterior) || "—"} → {legible(hecho.estado_nuevo) || "—"}
                  </span>
                  <span className="font-body text-label-sm text-text-secondary">Fuente: {legible(hecho.fuente)}</span>
                </div>
              </li>
            );
          })}
          {ficha.historial.length === 0 && <li className="font-body text-body-md text-text-secondary">Sin eventos registrados.</li>}
        </ol>
      </section>
    </main>
  );
}

function Par({ etiqueta, valor, mono = false }: { etiqueta: string; valor: string; mono?: boolean }) {
  return (
    <div className="flex items-center justify-between gap-4 pt-2 border-t border-border first:pt-0 first:border-t-0">
      <span className="font-label text-label-sm text-text-secondary">{etiqueta}</span>
      <span className={mono ? "font-mono text-mono-md text-azul-oscuro tabular-nums" : "font-label text-label-lg text-azul-oscuro text-right"}>{valor}</span>
    </div>
  );
}

function Chip({ tono, children }: { tono: "turquesa" | "ambar" | "coral" | "gris"; children: React.ReactNode }) {
  const clases = {
    turquesa: "bg-turquesa-tinte text-on-turquesa-tinte border-turquesa",
    ambar: "bg-ambar-tinte text-on-ambar-tinte border-ambar",
    coral: "bg-coral-tinte text-on-coral-tinte border-coral",
    gris: "bg-surface-soft text-text-secondary border-border",
  }[tono];
  return <span className={`px-3 py-1 rounded-full font-label text-label-sm border ${clases}`}>{children}</span>;
}
