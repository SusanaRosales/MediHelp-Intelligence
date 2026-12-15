"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { Icono } from "../../../components/Icono";
import { Aviso, Boton, CAMPO, Cabecera, Eyebrow, Tarjeta, Vacio } from "../../../components/ui";
import { ErrorApi, pedir } from "../../../lib/api";
import { fechaHora, hora, legible, posicion } from "../../../lib/formato";
import { cerrarSesion, guardarSesion, leerSesion, Sesion } from "../../../lib/sesion";

type Responsabilidad = { id: string; accion: string; descripcion: string; area: string | null; turno: string | null };
type PersonaFila = {
  id: string;
  nombre: string;
  cargo: string;
  especialidad: string;
  activa: boolean;
  turno: string;
  identificacion: string;
  area_id: string | null;
  area: string | null;
  responsabilidades: Responsabilidad[];
};
type Area = { id: string; nombre: string; piso: number };
type Catalogo = { accion: string; descripcion: string };
type Delegacion = { id: string; delegante: string; delegado: string; delegado_id: string; accion: string; motivo: string; vencimiento: string | null };
type Panorama = {
  hospital: string;
  meta_ocupacion: number;
  banda_baja: number;
  banda_alta: number;
  aviso_saturacion: number;
  areas: Area[];
  catalogo: Catalogo[];
  acciones_criticas: { accion: string; critica: boolean; exige_rfid: boolean }[];
  parametros_recorrido: { codigo: string; descripcion: string; minutos: number }[];
  personas: PersonaFila[];
  delegaciones: Delegacion[];
  conectores: { tipo: string; estado: string; ultimo_hecho_en: string | null; ultimo_error: string | null }[];
  bitacora: { hora: string; autor: string; entidad: string; anterior?: Record<string, unknown> | null; nuevo?: Record<string, unknown> | null }[];
};

const VACIO = { nombre: "", cargo: "", especialidad: "", identificacion: "", rfid: "", area_id: "", turno: "manana", responsabilidades: [] as string[] };
const AVISO_ADMIN = "Para asignar responsabilidades entre con dev-Ascendra, dev-Paez o dev-Rosales.";
const TURNOS: Record<string, string> = { manana: "Mañana (06:00–14:00)", tarde: "Tarde (14:00–22:00)", noche: "Noche (22:00–06:00)" };

export default function Institucion() {
  const [datos, setDatos] = useState<Panorama | null>(null);
  const [sesion, setSesion] = useState<Sesion | null>(null);
  const [credencial, setCredencial] = useState("");
  const [alta, setAlta] = useState(VACIO);
  const [rfidNueva, setRfidNueva] = useState<{ nombre: string; rfid: string } | null>(null);
  const [busqueda, setBusqueda] = useState("");
  const [elegida, setElegida] = useState<string | null>(null);
  const [accion, setAccion] = useState("confirmar_atencion");
  const [areaAsignacion, setAreaAsignacion] = useState("");
  const [delegado, setDelegado] = useState("");
  const [horas, setHoras] = useState("4");
  const [motivo, setMotivo] = useState("");
  const [umbrales, setUmbrales] = useState<Record<string, number>>({});
  const [meta, setMeta] = useState({ meta_ocupacion: 0.85, banda_baja: 0.82, banda_alta: 0.88, aviso_saturacion: 0.9 });
  const [nuevaCritica, setNuevaCritica] = useState("");
  const [aviso, setAviso] = useState("");
  const [error, setError] = useState("");

  function cargar() {
    pedir<Panorama>("/api/institucion")
      .then((panorama) => {
        setDatos(panorama);
        setUmbrales(Object.fromEntries((panorama.parametros_recorrido || []).map((p) => [p.codigo, p.minutos])));
        setMeta({
          meta_ocupacion: panorama.meta_ocupacion,
          banda_baja: panorama.banda_baja,
          banda_alta: panorama.banda_alta,
          aviso_saturacion: panorama.aviso_saturacion,
        });
      })
      .catch(() => setDatos(null));
  }

  useEffect(() => {
    setSesion(leerSesion());
    cargar();
  }, []);

  // Ejecuta una operación de administración con el pase de la sesión y recarga el panorama.
  async function administrar(operacion: (pase: string) => Promise<unknown>, ok: string, fallo: string) {
    if (!sesion) {
      setError("Entre con la credencial de administración.");
      return false;
    }
    try {
      await operacion(sesion.pase);
      setAviso(ok);
      setError("");
      cargar();
      return true;
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : fallo);
      setAviso("");
      return false;
    }
  }

  async function entrar(evento: FormEvent) {
    evento.preventDefault();
    try {
      const respuesta = await pedir<{ persona_id: string; nombre: string; cargo: string; pase: string; pase_expira: string; puede_administrar?: boolean }>(
        "/api/estacion/identificar",
        { method: "POST", body: JSON.stringify({ hospital_id: "hosp-demo", dispositivo_id: "torre-muro", tipo: "rfid", valor: credencial.trim() }) },
      );
      const nueva = { personaId: respuesta.persona_id, nombre: respuesta.nombre, cargo: respuesta.cargo, pase: respuesta.pase, dispositivoId: "torre-muro", expira: respuesta.pase_expira, puedeAdministrar: Boolean(respuesta.puede_administrar) };
      guardarSesion(nueva);
      setSesion(nueva);
      setError("");
      setCredencial("");
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "Credencial no reconocida.");
    }
  }

  async function crear(evento: FormEvent) {
    evento.preventDefault();
    if (!sesion) {
      setError("Entre con la credencial de administración.");
      return;
    }
    try {
      const creada = await pedir<{ nombre: string; rfid: string }>(
        "/api/institucion/personas",
        { method: "POST", body: JSON.stringify({ ...alta, area_id: alta.area_id || null }) },
        sesion.pase,
      );
      setRfidNueva({ nombre: creada.nombre, rfid: creada.rfid });
      setAviso(`${creada.nombre} quedó de alta.`);
      setAlta({ ...VACIO, responsabilidades: [] });
      setError("");
      cargar();
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo dar de alta.");
    }
  }

  const baja = (persona: PersonaFila, activa: boolean) =>
    administrar(
      (pase) => pedir(`/api/institucion/personas/${persona.id}`, { method: "POST", body: JSON.stringify({ activa }) }, pase),
      activa ? `${persona.nombre} volvió a estar activa.` : `${persona.nombre} está de baja. Su historial permanece.`,
      "No se pudo cambiar el estado.",
    );

  function cambiarCredencial() {
    cerrarSesion();
    setSesion(null);
    setCredencial("");
    setError("");
    setAviso("");
  }

  async function darResponsabilidad(evento: FormEvent) {
    evento.preventDefault();
    if (!elegida) return;
    if (!sesion?.puedeAdministrar) {
      setError(AVISO_ADMIN);
      setAviso("");
      return;
    }
    try {
      const fila = await pedir<{ creada: boolean }>(
        `/api/institucion/personas/${elegida}/responsabilidades`,
        { method: "POST", body: JSON.stringify({ accion, area_id: areaAsignacion || null }) },
        sesion.pase,
      );
      setAviso(fila.creada ? "Responsabilidad asignada." : "Esa persona ya tenía esa responsabilidad en esa área.");
      setError("");
      cargar();
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo asignar.");
      setAviso("");
    }
  }

  const quitar = (id: string) =>
    administrar((pase) => pedir(`/api/institucion/asignaciones/${id}/retirar`, { method: "POST" }, pase), "Responsabilidad retirada.", "No se pudo retirar.");

  async function delegarFuncion(evento: FormEvent) {
    evento.preventDefault();
    if (!delegado) {
      setError("Elija quién recibe la función.");
      return;
    }
    const hecho = await administrar(
      (pase) => pedir("/api/institucion/delegaciones", {
        method: "POST",
        body: JSON.stringify({ delegado_id: delegado, accion, horas: Number(horas), motivo, area_id: areaAsignacion || null }),
      }, pase),
      "Delegación vigente. Al vencer, desaparece sola.",
      "No se pudo delegar. Solo se delega lo que uno mismo tiene.",
    );
    if (hecho) setMotivo("");
  }

  const revocar = (id: string) =>
    administrar((pase) => pedir(`/api/institucion/delegaciones/${id}/revocar`, { method: "POST" }, pase), "Delegación revocada.", "No se pudo revocar.");

  const configurarAccion = (nombre: string, critica: boolean, exige_rfid: boolean) =>
    administrar(
      (pase) => pedir(`/api/institucion/acciones/${nombre}`, { method: "POST", body: JSON.stringify({ critica, exige_rfid }) }, pase),
      `Política de «${legible(nombre)}» actualizada.`,
      "No se pudo cambiar la política.",
    );

  async function guardarUmbrales() {
    const cambiados = (datos?.parametros_recorrido || []).filter((p) => umbrales[p.codigo] !== p.minutos);
    if (!cambiados.length) {
      setAviso("Los umbrales no cambiaron.");
      return;
    }
    await administrar(
      async (pase) => {
        for (const p of cambiados) {
          await pedir(`/api/institucion/recorrido/${p.codigo}`, { method: "POST", body: JSON.stringify({ minutos: umbrales[p.codigo] }) }, pase);
        }
      },
      "Umbrales del recorrido guardados.",
      "No se pudieron guardar los umbrales.",
    );
  }

  const guardarMeta = () =>
    administrar(
      (pase) => pedir("/api/institucion/meta", { method: "POST", body: JSON.stringify(meta) }, pase),
      "Meta y banda de ocupación guardadas. La torre usa la escala nueva.",
      "No se pudo guardar la meta.",
    );

  const cambiarConector = (tipo: string, estado: string) =>
    administrar(
      (pase) => pedir(`/api/institucion/conectores/${tipo}`, { method: "POST", body: JSON.stringify({ estado }) }, pase),
      `Conector ${tipo.toUpperCase()} ${estado === "activo" ? "activado" : "detenido"}.`,
      "No se pudo cambiar el conector.",
    );

  const personas = useMemo(() => {
    const texto = busqueda.trim().toLowerCase();
    return (datos?.personas || []).filter((p) => !texto || `${p.nombre} ${p.cargo} ${p.area || ""}`.toLowerCase().includes(texto));
  }, [datos, busqueda]);
  const persona = datos?.personas.find((fila) => fila.id === elegida);
  const criticasDisponibles = (datos?.catalogo || []).filter((c) => !(datos?.acciones_criticas || []).some((a) => a.accion === c.accion));

  return (
    <main className="p-6 grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      <div className="lg:col-span-8 flex flex-col gap-6">
        <section className="entra-cascada bg-azul-oscuro text-on-azul-oscuro rounded-lg p-6 mh-sombra flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-col gap-1 max-w-xl">
            <span className="font-eyebrow text-eyebrow uppercase text-turquesa">{datos?.hospital || "Institución"}</span>
            <h2 className="font-headline text-headline-md">Administración del personal y de las reglas</h2>
            <p className="font-body text-body-md text-gris">Dar de baja no borra el historial ni el gemelo. Cada cambio queda en la bitácora.</p>
          </div>
          <div className="flex flex-col items-stretch gap-2 sm:items-end">
            {sesion && (
              <span className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-azul-profundo border border-azul-medio font-label text-label-sm">
                <Icono nombre="escudo" className="w-4 h-4 text-turquesa" /> Sesión de {sesion.nombre}
              </span>
            )}
            <div className="flex flex-wrap items-center gap-2">
              {sesion && <Boton type="button" variante="secundario" onClick={cambiarCredencial}>Cambiar credencial</Boton>}
              {!sesion?.puedeAdministrar && (
                <form onSubmit={entrar} className="flex items-center gap-2">
                  <label htmlFor="credencial-admin" className="sr-only">Credencial de administración</label>
                  <input id="credencial-admin" value={credencial} onChange={(e) => setCredencial(e.target.value)} placeholder="Credencial de administración" className="focus-ring rounded-full bg-azul-profundo border border-azul-medio px-4 py-2 font-mono text-mono-md text-on-azul-oscuro placeholder:text-gris" />
                  <Boton type="submit">Entrar</Boton>
                </form>
              )}
            </div>
            {sesion && !sesion.puedeAdministrar && <p className="font-body text-label-sm text-gris max-w-sm sm:text-right">{AVISO_ADMIN}</p>}
          </div>
        </section>

        {(error || aviso) && <div className="flex flex-col gap-2">{error && <Aviso tono="error">{error}</Aviso>}{aviso && <Aviso tono="ok">{aviso}</Aviso>}</div>}

        <Tarjeta etiqueta="Personas" className="gap-5">
          <Cabecera eyebrow="1 · Personas" titulo="Personal autorizado y credenciales RFID">
            <span className="font-label text-label-sm text-text-secondary">{datos?.personas.length ?? 0} personas</span>
          </Cabecera>
          <input type="search" value={busqueda} onChange={(e) => setBusqueda(e.target.value)} placeholder="Buscar por nombre, cargo o área…" aria-label="Buscar persona" className={CAMPO} />
          <div className="divide-y divide-border border border-border rounded-md max-h-[360px] overflow-y-auto">
            {personas.map((fila) => (
              <button
                key={fila.id}
                type="button"
                onClick={() => setElegida(fila.id === elegida ? null : fila.id)}
                aria-pressed={elegida === fila.id}
                className={`focus-ring w-full flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-left transition-colors duration-hover-focus ${elegida === fila.id ? "bg-turquesa-tinte" : "hover:bg-surface-soft"}`}
              >
                <span className="flex flex-col">
                  <span className={`font-label text-label-lg ${fila.activa ? "text-azul-oscuro" : "text-text-muted line-through"}`}>{fila.nombre}</span>
                  <span className="font-body text-label-sm text-text-secondary">{fila.cargo}{fila.area ? ` · ${fila.area}` : ""}</span>
                </span>
                <span className={`px-2.5 py-0.5 rounded-full font-label text-label-sm ${fila.activa ? "bg-surface-soft border border-border text-text-secondary" : "bg-coral-tinte text-on-coral-tinte"}`}>
                  {fila.activa ? legible(fila.turno) : "De baja"}
                </span>
              </button>
            ))}
            {datos && personas.length === 0 && <p className="px-4 py-4 font-body text-body-md text-text-secondary">Nadie coincide con la búsqueda.</p>}
          </div>

          <form onSubmit={crear} className="bg-surface-soft border border-border rounded-md p-4 flex flex-col gap-4">
            <span className="font-label text-label-lg text-azul-oscuro">Registrar nueva persona</span>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <input required placeholder="Nombre completo" value={alta.nombre} onChange={(e) => setAlta({ ...alta, nombre: e.target.value })} className={`${CAMPO} bg-surface`} />
              <input required placeholder="Cargo" value={alta.cargo} onChange={(e) => setAlta({ ...alta, cargo: e.target.value })} className={`${CAMPO} bg-surface`} />
              <input placeholder="Especialidad" value={alta.especialidad} onChange={(e) => setAlta({ ...alta, especialidad: e.target.value })} className={`${CAMPO} bg-surface`} />
              <input required placeholder="Identificación" value={alta.identificacion} onChange={(e) => setAlta({ ...alta, identificacion: e.target.value })} className={`${CAMPO} bg-surface`} />
              <input required placeholder="Credencial RFID" value={alta.rfid} onChange={(e) => setAlta({ ...alta, rfid: e.target.value })} className={`${CAMPO} bg-surface font-mono`} />
              <select value={alta.area_id} onChange={(e) => setAlta({ ...alta, area_id: e.target.value })} className={`${CAMPO} bg-surface`} aria-label="Área">
                <option value="">Sin área fija</option>
                {(datos?.areas || []).map((area) => <option key={area.id} value={area.id}>{area.nombre}</option>)}
              </select>
              <select value={alta.turno} onChange={(e) => setAlta({ ...alta, turno: e.target.value })} className={`${CAMPO} bg-surface`} aria-label="Turno">
                {Object.entries(TURNOS).map(([valor, nombre]) => <option key={valor} value={valor}>{nombre}</option>)}
              </select>
              <label className="flex flex-col gap-1 font-label text-label-sm text-text-secondary md:col-span-2">
                Responsabilidades
                <select
                  multiple
                  value={alta.responsabilidades}
                  onChange={(e) => setAlta({ ...alta, responsabilidades: Array.from(e.target.selectedOptions, (opcion) => opcion.value) })}
                  className={`${CAMPO} bg-surface h-32`}
                  aria-label="Responsabilidades"
                >
                  {(datos?.catalogo || []).map((item) => <option key={item.accion} value={item.accion}>{item.descripcion}</option>)}
                </select>
              </label>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="font-body text-label-sm text-text-secondary">La credencial se muestra una sola vez. Puede elegir varias responsabilidades.</span>
              <Boton type="submit" disabled={!sesion?.puedeAdministrar}>Crear persona</Boton>
            </div>
          </form>
          {rfidNueva && (
            <div className="entra-cascada rounded-md border border-turquesa bg-turquesa-tinte p-4 flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-col gap-0.5">
                <span className="font-label text-label-sm text-on-turquesa-tinte">Credencial RFID de {rfidNueva.nombre} (visible una sola vez)</span>
                <span className="font-mono text-title-md text-azul-oscuro tabular-nums">{rfidNueva.rfid}</span>
              </div>
              <div className="flex gap-2">
                <Boton variante="secundario" onClick={() => navigator.clipboard?.writeText(rfidNueva.rfid)}>Copiar</Boton>
                <Boton variante="secundario" onClick={() => setRfidNueva(null)}>Ocultar</Boton>
              </div>
            </div>
          )}
        </Tarjeta>

        <Tarjeta etiqueta="Responsabilidades">
          <Cabecera eyebrow="2 · Responsabilidades" titulo={persona ? persona.nombre : "Asignación por persona, área y delegación"} />
          {!persona ? (
            <Vacio>Elija una persona en la lista de arriba para ver y cambiar sus responsabilidades.</Vacio>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="font-body text-body-md text-text-secondary">{persona.identificacion} · {persona.especialidad || "sin especialidad"} · turno {legible(persona.turno)}</p>
                <Boton variante={persona.activa ? "peligro" : "primario"} onClick={() => baja(persona, !persona.activa)}>
                  {persona.activa ? "Dar de baja" : "Reactivar"}
                </Boton>
              </div>
              <div className="flex flex-wrap gap-2">
                {persona.responsabilidades.map((item) => (
                  <span key={item.id} className="inline-flex items-center gap-2 pl-3 pr-1 py-1 rounded-full bg-azul-tinte text-on-azul-tinte font-label text-label-sm">
                    {item.descripcion}{item.area ? ` · ${item.area}` : ""}
                    <button type="button" onClick={() => quitar(item.id)} aria-label={`Quitar ${item.descripcion}`} className="focus-ring w-6 h-6 rounded-full bg-surface inline-flex items-center justify-center hover:text-coral">
                      <Icono nombre="cerrar" className="w-3.5 h-3.5" />
                    </button>
                  </span>
                ))}
                {persona.responsabilidades.length === 0 && <span className="font-body text-label-sm text-text-secondary">Sin responsabilidades asignadas.</span>}
              </div>
              <form onSubmit={darResponsabilidad} className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
                {!sesion?.puedeAdministrar && <p className="md:col-span-3 font-body text-label-sm text-text-secondary">{AVISO_ADMIN}</p>}
                <label className="flex flex-col gap-1 font-label text-label-sm text-text-secondary">
                  Función
                  <select value={accion} onChange={(e) => setAccion(e.target.value)} className={CAMPO}>
                    {(datos?.catalogo || []).map((item) => <option key={item.accion} value={item.accion}>{item.descripcion}</option>)}
                  </select>
                </label>
                <label className="flex flex-col gap-1 font-label text-label-sm text-text-secondary">
                  Área
                  <select value={areaAsignacion} onChange={(e) => setAreaAsignacion(e.target.value)} className={CAMPO}>
                    <option value="">Todo el hospital</option>
                    {(datos?.areas || []).map((area) => <option key={area.id} value={area.id}>{area.nombre}</option>)}
                  </select>
                </label>
                <Boton type="submit" disabled={!sesion?.puedeAdministrar}>Asignar responsabilidad</Boton>
              </form>
              <form onSubmit={delegarFuncion} className="bg-surface-soft border border-border rounded-md p-4 flex flex-col gap-3">
                <span className="font-label text-label-lg text-azul-oscuro">Delegar la función elegida (solo lo que esta sesión posee)</span>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <select value={delegado} onChange={(e) => setDelegado(e.target.value)} className={`${CAMPO} bg-surface md:col-span-2`} aria-label="Quién la recibe">
                    <option value="">Quién la recibe</option>
                    {(datos?.personas || []).filter((fila) => fila.activa && fila.id !== sesion?.personaId).map((fila) => (
                      <option key={fila.id} value={fila.id}>{fila.nombre}</option>
                    ))}
                  </select>
                  <label className="flex items-center gap-2 font-label text-label-sm text-text-secondary">
                    <input type="number" min={1} max={72} value={horas} onChange={(e) => setHoras(e.target.value)} className={`${CAMPO} bg-surface w-20 font-mono`} aria-label="Horas de vigencia" />
                    horas
                  </label>
                  <input placeholder="Motivo" value={motivo} onChange={(e) => setMotivo(e.target.value)} className={`${CAMPO} bg-surface`} />
                </div>
                <Boton type="submit" variante="contorno" className="self-end">Delegar</Boton>
              </form>
            </>
          )}
          <div className="flex flex-col gap-2 pt-2 border-t border-border">
            <Eyebrow>Delegaciones vigentes</Eyebrow>
            {(datos?.delegaciones || []).map((fila) => (
              <div key={fila.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 rounded-md bg-surface-soft border border-border">
                <span className="font-body text-body-md text-text-primary">
                  {fila.delegante} → <b>{fila.delegado}</b> · {legible(fila.accion)}
                  {fila.vencimiento && <span className="font-mono text-mono-md text-text-secondary"> · vence {fechaHora(fila.vencimiento)}</span>}
                </span>
                <Boton variante="secundario" onClick={() => revocar(fila.id)}>Revocar</Boton>
              </div>
            ))}
            {(datos?.delegaciones || []).length === 0 && <p className="font-body text-label-sm text-text-secondary">No hay delegaciones abiertas.</p>}
          </div>
        </Tarjeta>

        <Tarjeta etiqueta="Acciones críticas">
          <Cabecera eyebrow="3 · Acciones críticas" titulo="Política de confirmación y credencial RFID">
            <span className="font-body text-label-sm text-text-secondary max-w-xs">Una acción crítica siempre pide confirmación explícita. La credencial RFID es opcional.</span>
          </Cabecera>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-border font-label text-label-sm text-text-secondary">
                  <th className="py-2.5 pr-4">Acción</th>
                  <th className="py-2.5 pr-4">Crítica</th>
                  <th className="py-2.5 text-right">Exige RFID</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {(datos?.acciones_criticas || []).map((fila) => (
                  <tr key={fila.accion}>
                    <td className="py-3 pr-4 font-label text-label-lg text-azul-oscuro">{legible(fila.accion)}</td>
                    <td className="py-3 pr-4"><Interruptor activo={fila.critica} etiqueta={`Crítica: ${fila.accion}`} alCambiar={(v) => configurarAccion(fila.accion, v, fila.exige_rfid)} /></td>
                    <td className="py-3 text-right"><Interruptor activo={fila.exige_rfid} etiqueta={`Exige RFID: ${fila.accion}`} alCambiar={(v) => configurarAccion(fila.accion, fila.critica, v)} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {criticasDisponibles.length > 0 && (
            <div className="flex flex-wrap items-center gap-3">
              <select value={nuevaCritica} onChange={(e) => setNuevaCritica(e.target.value)} className={`${CAMPO} flex-1`} aria-label="Marcar otra acción como crítica">
                <option value="">Marcar otra acción como crítica…</option>
                {criticasDisponibles.map((c) => <option key={c.accion} value={c.accion}>{c.descripcion}</option>)}
              </select>
              <Boton variante="secundario" disabled={!nuevaCritica} onClick={() => { void configurarAccion(nuevaCritica, true, false); setNuevaCritica(""); }}>
                Marcar como crítica
              </Boton>
            </div>
          )}
        </Tarjeta>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Tarjeta etiqueta="Umbrales del recorrido" className="justify-between">
            <div className="flex flex-col gap-1">
              <Eyebrow>4 · Umbrales del recorrido</Eyebrow>
              <h2 className="font-headline text-title-md text-azul-oscuro">Alertas por tiempo</h2>
            </div>
            <div className="flex flex-col gap-3">
              {(datos?.parametros_recorrido || []).map((p) => (
                <div key={p.codigo} className="bg-surface-soft border border-border rounded-md p-3.5 flex items-center justify-between gap-3">
                  <span className="font-label text-label-sm text-azul-oscuro">{p.descripcion || legible(p.codigo)}</span>
                  <div className="inline-flex items-center gap-2 shrink-0">
                    <button type="button" aria-label="Menos minutos" onClick={() => setUmbrales((u) => ({ ...u, [p.codigo]: Math.max(5, (u[p.codigo] ?? p.minutos) - 5) }))} className="focus-ring w-7 h-7 rounded-full bg-surface border border-border text-azul-oscuro font-bold">-</button>
                    <span className="font-mono text-mono-md text-azul-oscuro w-16 text-center tabular-nums">{umbrales[p.codigo] ?? p.minutos} min</span>
                    <button type="button" aria-label="Más minutos" onClick={() => setUmbrales((u) => ({ ...u, [p.codigo]: (u[p.codigo] ?? p.minutos) + 5 }))} className="focus-ring w-7 h-7 rounded-full bg-surface border border-border text-azul-oscuro font-bold">+</button>
                  </div>
                </div>
              ))}
            </div>
            <Boton onClick={guardarUmbrales} className="w-full">Guardar umbrales</Boton>
          </Tarjeta>

          <Tarjeta etiqueta="Meta de ocupación" className="justify-between">
            <div className="flex flex-col gap-1">
              <Eyebrow>5 · Meta de ocupación</Eyebrow>
              <h2 className="font-headline text-title-md text-azul-oscuro">
                Meta {Math.round(meta.meta_ocupacion * 100)} % · Banda {Math.round(meta.banda_baja * 100)}–{Math.round(meta.banda_alta * 100)} % · Aviso {Math.round(meta.aviso_saturacion * 100)} %
              </h2>
            </div>
            <div className="relative h-7 rounded-full bg-surface-soft border border-border overflow-hidden" aria-hidden="true">
              <div className="interp-500 absolute inset-y-0 bg-turquesa-tinte" style={{ left: posicion(meta.banda_baja), width: `${parseFloat(posicion(meta.banda_alta)) - parseFloat(posicion(meta.banda_baja))}%` }} />
              <div className="absolute inset-y-0 w-0.5 bg-turquesa" style={{ left: posicion(meta.meta_ocupacion) }} />
              <div className="absolute inset-y-0 w-0.5 bg-ambar" style={{ left: posicion(meta.aviso_saturacion) }} />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Deslizador etiqueta="Mínimo banda" valor={meta.banda_baja} min={70} max={85} alCambiar={(v) => setMeta({ ...meta, banda_baja: v })} />
              <Deslizador etiqueta="Máximo banda" valor={meta.banda_alta} min={85} max={95} alCambiar={(v) => setMeta({ ...meta, banda_alta: v })} />
              <Deslizador etiqueta="Meta" valor={meta.meta_ocupacion} min={75} max={92} alCambiar={(v) => setMeta({ ...meta, meta_ocupacion: v })} />
              <Deslizador etiqueta="Aviso" valor={meta.aviso_saturacion} min={85} max={98} alCambiar={(v) => setMeta({ ...meta, aviso_saturacion: v })} />
            </div>
            <Boton onClick={guardarMeta} className="w-full">Guardar meta</Boton>
          </Tarjeta>
        </div>

        <Tarjeta etiqueta="Conectores de datos">
          <Cabecera eyebrow="6 · Conectores" titulo="Fuentes e integraciones" />
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
            {(datos?.conectores || []).map((c) => {
              const activo = c.estado === "activo";
              const falla = !!c.ultimo_error;
              const caja = falla ? "border-coral bg-coral-tinte/40" : activo ? "border-border" : "border-border bg-surface-soft";
              return (
                <div key={c.tipo} className={`border rounded-md p-3.5 flex flex-col gap-2 ${caja}`}>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-label-lg text-azul-oscuro">{c.tipo.toUpperCase()}</span>
                    <span className={`w-2.5 h-2.5 rounded-full ${falla ? "bg-coral" : activo ? "bg-turquesa respira-vivo" : "bg-gris"}`} />
                  </div>
                  <span className={`px-2 py-0.5 rounded-full font-label text-label-sm w-fit ${falla ? "bg-coral-tinte text-on-coral-tinte" : activo ? "bg-turquesa-tinte text-on-turquesa-tinte" : "bg-surface border border-border text-text-secondary"}`}>
                    {falla ? "Con error" : legible(c.estado)}
                  </span>
                  <span className="font-mono text-label-sm text-text-secondary tabular-nums">{c.ultimo_hecho_en ? hora(c.ultimo_hecho_en) : "sin hechos"}</span>
                  {c.ultimo_error && <span className="font-body text-label-sm text-on-coral-tinte">{c.ultimo_error}</span>}
                  <button type="button" onClick={() => cambiarConector(c.tipo, activo ? "detenido" : "activo")} className="focus-ring self-start font-label text-label-sm text-on-turquesa-tinte underline">
                    {activo ? "Detener" : "Activar"}
                  </button>
                </div>
              );
            })}
          </div>
          <p className="font-body text-label-sm text-text-secondary">Un conector se enciende cuando el canal real está documentado. Esta demostración no certifica una conexión en producción.</p>
        </Tarjeta>
      </div>

      <aside aria-label="Bitácora de cambios" className="lg:col-span-4 lg:sticky lg:top-6 entra-cascada bg-surface border border-border rounded-lg p-5 mh-sombra flex flex-col gap-4">
        <div className="flex items-center justify-between pb-3 border-b border-border">
          <div className="flex flex-col gap-0.5">
            <Eyebrow>Bitácora</Eyebrow>
            <h2 className="font-headline text-title-md text-azul-oscuro">Cambios recientes</h2>
          </div>
          <span className="px-2.5 py-0.5 rounded-full bg-surface-soft border border-border font-mono text-label-sm text-text-secondary">Inmutable</span>
        </div>
        <ol className="flex flex-col gap-3 max-h-[70vh] overflow-y-auto pr-1">
          {(datos?.bitacora || []).map((fila, indice) => (
            <li key={indice} className="alerta-item border border-border border-l-4 border-l-turquesa rounded-md p-3 flex flex-col gap-1 bg-surface-soft">
              <div className="flex items-center justify-between gap-2">
                <span className="font-label text-label-sm text-azul-oscuro">{fila.autor}</span>
                <span className="font-mono text-label-sm text-text-secondary tabular-nums">{fechaHora(fila.hora)}</span>
              </div>
              <span className="font-body text-label-sm text-text-primary">{legible(fila.entidad)}</span>
            </li>
          ))}
          {datos && datos.bitacora.length === 0 && <li className="font-body text-label-sm text-text-secondary">Sin cambios registrados.</li>}
        </ol>
      </aside>
    </main>
  );
}

function Interruptor({ activo, etiqueta, alCambiar }: { activo: boolean; etiqueta: string; alCambiar: (valor: boolean) => void }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={activo}
      aria-label={etiqueta}
      onClick={() => alCambiar(!activo)}
      className={`focus-ring w-12 h-7 rounded-full p-1 inline-flex items-center transition-colors duration-state-change ${activo ? "bg-turquesa justify-end" : "bg-gris justify-start"}`}
    >
      <span className="w-5 h-5 rounded-full bg-surface block" />
    </button>
  );
}

function Deslizador({ etiqueta, valor, min, max, alCambiar }: { etiqueta: string; valor: number; min: number; max: number; alCambiar: (valor: number) => void }) {
  return (
    <label className="flex flex-col gap-1 font-mono text-label-sm text-text-secondary">
      <span>{etiqueta}: <span className="text-azul-oscuro">{Math.round(valor * 100)} %</span></span>
      <input type="range" min={min} max={max} value={Math.round(valor * 100)} onChange={(e) => alCambiar(Number(e.target.value) / 100)} className="slider-turquesa focus-ring w-full" />
    </label>
  );
}
