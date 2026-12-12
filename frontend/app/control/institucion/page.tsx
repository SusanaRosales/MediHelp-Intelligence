"use client";

import { FormEvent, useEffect, useState } from "react";
import { ErrorApi, pedir } from "../../../lib/api";
import { guardarSesion, leerSesion, Sesion } from "../../../lib/sesion";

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
type Area = { id: string; nombre: string };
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
  personas: PersonaFila[];
  delegaciones: Delegacion[];
  conectores: { tipo: string; estado: string; ultimo_error: string | null }[];
  bitacora: { hora: string; autor: string; entidad: string }[];
};

const VACIO = { nombre: "", cargo: "", especialidad: "", identificacion: "", rfid: "", area_id: "", turno: "manana" };

export default function Institucion() {
  const [datos, setDatos] = useState<Panorama | null>(null);
  const [sesion, setSesion] = useState<Sesion | null>(null);
  const [credencial, setCredencial] = useState("");
  const [alta, setAlta] = useState(VACIO);
  const [elegida, setElegida] = useState<string | null>(null);
  const [accion, setAccion] = useState("confirmar_atencion");
  const [areaAsignacion, setAreaAsignacion] = useState("");
  const [delegado, setDelegado] = useState("");
  const [horas, setHoras] = useState("4");
  const [motivo, setMotivo] = useState("");
  const [aviso, setAviso] = useState("");
  const [error, setError] = useState("");

  function cargar() {
    pedir<Panorama>("/api/institucion").then(setDatos).catch(() => setDatos(null));
  }

  useEffect(() => {
    setSesion(leerSesion());
    cargar();
  }, []);

  async function entrar(evento: FormEvent) {
    evento.preventDefault();
    try {
      const respuesta = await pedir<{ persona_id: string; nombre: string; cargo: string; pase: string; pase_expira: string }>(
        "/api/estacion/identificar",
        { method: "POST", body: JSON.stringify({ hospital_id: "hosp-demo", dispositivo_id: "torre-muro", tipo: "rfid", valor: credencial.trim() }) },
      );
      const nueva = { personaId: respuesta.persona_id, nombre: respuesta.nombre, cargo: respuesta.cargo, pase: respuesta.pase, dispositivoId: "torre-muro", expira: respuesta.pase_expira };
      guardarSesion(nueva);
      setSesion(nueva);
      setError("");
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
      const creada = await pedir<{ nombre: string; rfid: string }>("/api/institucion/personas", {
        method: "POST",
        body: JSON.stringify({ ...alta, area_id: alta.area_id || null }),
      }, sesion.pase);
      setAviso(`${creada.nombre} quedó de alta. Credencial RFID: ${creada.rfid}. Anótela: el sistema no la vuelve a mostrar.`);
      setAlta(VACIO);
      setError("");
      cargar();
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo dar de alta.");
    }
  }

  async function baja(persona: PersonaFila, activa: boolean) {
    if (!sesion) return;
    try {
      await pedir(`/api/institucion/personas/${persona.id}`, { method: "POST", body: JSON.stringify({ activa }) }, sesion.pase);
      setAviso(activa ? `${persona.nombre} volvió a estar activa.` : `${persona.nombre} está de baja. Su historial permanece.`);
      setError("");
      cargar();
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo cambiar el estado.");
    }
  }

  async function darResponsabilidad(evento: FormEvent) {
    evento.preventDefault();
    if (!sesion || !elegida) return;
    try {
      await pedir(`/api/institucion/personas/${elegida}/responsabilidades`, {
        method: "POST",
        body: JSON.stringify({ accion, area_id: areaAsignacion || null }),
      }, sesion.pase);
      setError("");
      cargar();
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo asignar.");
    }
  }

  async function quitar(id: string) {
    if (!sesion) return;
    try {
      await pedir(`/api/institucion/asignaciones/${id}/retirar`, { method: "POST" }, sesion.pase);
      cargar();
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo retirar.");
    }
  }

  async function delegarFuncion(evento: FormEvent) {
    evento.preventDefault();
    if (!sesion || !elegida) return;
    try {
      await pedir("/api/institucion/delegaciones", {
        method: "POST",
        body: JSON.stringify({ delegado_id: delegado, accion, horas: Number(horas), motivo, area_id: areaAsignacion || null }),
      }, sesion.pase);
      setMotivo("");
      setAviso("Delegación vigente. Al vencer, desaparece sola.");
      cargar();
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo delegar. Solo se delega lo que uno mismo tiene.");
    }
  }

  async function revocar(id: string) {
    if (!sesion) return;
    try {
      await pedir(`/api/institucion/delegaciones/${id}/revocar`, { method: "POST" }, sesion.pase);
      cargar();
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo revocar.");
    }
  }

  const persona = datos?.personas.find((fila) => fila.id === elegida);

  return (
    <main className="hoja institucion">
      <section>
        <h1>{datos?.hospital || "Institución"}</h1>
        <p>El alta, la baja y la gestión del personal corresponden a dev-Ascendra, dev-Paez y dev-Rosales. Dar de baja no borra el historial ni el gemelo.</p>
        {!sesion && (
          <form className="meta-form" onSubmit={entrar}>
            <label>Credencial de administración<input value={credencial} onChange={(e) => setCredencial(e.target.value)} placeholder="dev-Ascendra" /></label>
            <button className="btn" type="submit">Entrar</button>
          </form>
        )}
        {sesion && <p>Sesión de {sesion.nombre}. Solo administración puede dar de alta o de baja.</p>}
        {error && <p className="error">{error}</p>}
        {aviso && <p>{aviso}</p>}

        <h2>Dar de alta</h2>
        <form className="alta" onSubmit={crear}>
          <input required placeholder="Nombre" value={alta.nombre} onChange={(e) => setAlta({ ...alta, nombre: e.target.value })} />
          <input required placeholder="Cargo" value={alta.cargo} onChange={(e) => setAlta({ ...alta, cargo: e.target.value })} />
          <input placeholder="Especialidad" value={alta.especialidad} onChange={(e) => setAlta({ ...alta, especialidad: e.target.value })} />
          <input required placeholder="Identificación" value={alta.identificacion} onChange={(e) => setAlta({ ...alta, identificacion: e.target.value })} />
          <input required placeholder="Credencial RFID" value={alta.rfid} onChange={(e) => setAlta({ ...alta, rfid: e.target.value })} />
          <select value={alta.area_id} onChange={(e) => setAlta({ ...alta, area_id: e.target.value })}>
            <option value="">Sin área fija</option>
            {(datos?.areas || []).map((area) => <option key={area.id} value={area.id}>{area.nombre}</option>)}
          </select>
          <select value={alta.turno} onChange={(e) => setAlta({ ...alta, turno: e.target.value })}>
            <option value="manana">Mañana</option>
            <option value="tarde">Tarde</option>
            <option value="noche">Noche</option>
          </select>
          <button className="btn" type="submit">Dar de alta</button>
        </form>

        <h2>Personal</h2>
        {(datos?.personas || []).map((fila) => (
          <button key={fila.id} className={elegida === fila.id ? "fila fila-boton sel" : "fila fila-boton"} type="button" onClick={() => setElegida(fila.id)}>
            <span>{fila.nombre} · {fila.cargo}{fila.area ? ` · ${fila.area}` : ""}</span>
            <span>{fila.activa ? fila.turno : "de baja"}</span>
          </button>
        ))}

        {persona && (
          <div className="detalle-persona">
            <h3>{persona.nombre}</h3>
            <p>{persona.identificacion} · {persona.especialidad || "sin especialidad"} · turno {persona.turno}</p>
            <button className="btn claro" type="button" onClick={() => baja(persona, !persona.activa)}>
              {persona.activa ? "Dar de baja" : "Reactivar"}
            </button>
            <h3>Responsabilidades</h3>
            {persona.responsabilidades.map((item) => (
              <div className="fila" key={item.id}>
                <span>{item.descripcion}{item.area ? ` · ${item.area}` : ""}</span>
                <button className="btn claro" type="button" onClick={() => quitar(item.id)}>Quitar</button>
              </div>
            ))}
            <form className="meta-form" onSubmit={darResponsabilidad}>
              <select value={accion} onChange={(e) => setAccion(e.target.value)}>
                {(datos?.catalogo || []).map((item) => <option key={item.accion} value={item.accion}>{item.descripcion}</option>)}
              </select>
              <select value={areaAsignacion} onChange={(e) => setAreaAsignacion(e.target.value)}>
                <option value="">Todo el hospital</option>
                {(datos?.areas || []).map((area) => <option key={area.id} value={area.id}>{area.nombre}</option>)}
              </select>
              <button className="btn" type="submit">Asignar</button>
            </form>
            <h3>Delegar una función que esta sesión posee</h3>
            <form className="meta-form" onSubmit={delegarFuncion}>
              <select value={delegado} onChange={(e) => setDelegado(e.target.value)}>
                <option value="">Quién la recibe</option>
                {(datos?.personas || []).filter((fila) => fila.activa && fila.id !== sesion?.personaId).map((fila) => (
                  <option key={fila.id} value={fila.id}>{fila.nombre}</option>
                ))}
              </select>
              <input value={horas} onChange={(e) => setHoras(e.target.value)} />
              <input placeholder="Motivo" value={motivo} onChange={(e) => setMotivo(e.target.value)} />
              <button className="btn" type="submit">Delegar</button>
            </form>
          </div>
        )}

        <h2>Delegaciones vigentes</h2>
        {(datos?.delegaciones || []).map((fila) => (
          <div className="fila" key={fila.id}>
            <span>{fila.delegante} → {fila.delegado} · {fila.accion}</span>
            <button className="btn claro" type="button" onClick={() => revocar(fila.id)}>Revocar</button>
          </div>
        ))}
        {(datos?.delegaciones || []).length === 0 && <p>No hay delegaciones abiertas.</p>}
      </section>
      <aside className="bitacora">
        <h2>Historial del cambio</h2>
        <ul>
          {(datos?.bitacora || []).map((fila, indice) => (
            <li key={indice}><strong>{fila.autor}</strong> · {fila.entidad}<div>{new Date(fila.hora).toLocaleString("es-CO")}</div></li>
          ))}
        </ul>
      </aside>
    </main>
  );
}
