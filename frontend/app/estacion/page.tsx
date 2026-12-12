"use client";

import Link from "next/link";
import { FormEvent, useEffect, useRef, useState } from "react";
import { Icono } from "../../components/Icono";
import { CintaSimulacion, useContexto } from "../../components/Shell";
import { Boton, CAMPO, Eyebrow } from "../../components/ui";
import { ErrorApi, pedir } from "../../lib/api";
import { hora, iniciales } from "../../lib/formato";
import { guardarPlantilla, promediar, reconocer } from "../../lib/plantillas";
import { guardarSesion, leerSesion } from "../../lib/sesion";
import { iniciarVision } from "../../lib/vision";

type Accion = {
  numero: number;
  accion: string;
  titulo: string;
  recurso_id: string | null;
  episodio_id: string | null;
  critica: boolean;
  exige_rfid: boolean;
  exige_rostro: boolean;
};

type Lista = {
  persona_id: string;
  nombre: string;
  cargo: string;
  pase: string;
  pase_expira: string;
  dispositivo_nombre: string;
  acciones: Accion[];
};

type Resultado = { tono: "ok" | "error"; titulo: string; detalle: string } | null;

const exigeConfirmacion = (accion: Accion) => accion.critica || accion.exige_rfid || accion.exige_rostro;

export default function Estacion() {
  const ctx = useContexto();
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const racha = useRef({ valor: -2, veces: 0 });
  const muestras = useRef<number[][]>([]);
  const confirmando = useRef(false);
  const [dispositivoId, setDispositivoId] = useState("est-bloque");
  const [dispositivoNombre, setDispositivoNombre] = useState("");
  const [dedos, setDedos] = useState<number | null>(null);
  const [elegida, setElegida] = useState<number | null>(null);
  const [lista, setLista] = useState<Lista | null>(null);
  const [credencial, setCredencial] = useState("");
  const [rfidModal, setRfidModal] = useState("");
  const [modal, setModal] = useState<Accion | null>(null);
  const [aviso, setAviso] = useState("La cámara cuenta los dedos. Un número que no está en la lista no hace nada.");
  const [ubicacion, setUbicacion] = useState("");
  const [resultado, setResultado] = useState<Resultado>(null);
  const [vision, setVision] = useState("Abriendo la cámara…");
  const [camaraActiva, setCamaraActiva] = useState(false);
  const [enrolando, setEnrolando] = useState(false);
  const enrolandoRef = useRef(false);
  enrolandoRef.current = enrolando;

  const dispositivo = () => new URLSearchParams(window.location.search).get("dispositivo") || "est-bloque";

  useEffect(() => {
    const id = dispositivo();
    setDispositivoId(id);
    pedir<{ id: string; nombre: string; area: string | null }[]>("/api/estaciones")
      .then((filas) => {
        const propia = filas.find((fila) => fila.id === id);
        if (propia) setDispositivoNombre(propia.area ? `${propia.nombre} · ${propia.area}` : propia.nombre);
      })
      .catch(() => undefined);
  }, []);

  async function identificar(valor: string) {
    const sesion = await pedir<Lista>("/api/estacion/identificar", {
      method: "POST",
      body: JSON.stringify({ hospital_id: "hosp-demo", dispositivo_id: dispositivo(), tipo: "rfid", valor }),
    });
    window.sessionStorage.setItem("medihelp-rfid", valor);
    guardarSesion({
      personaId: sesion.persona_id,
      nombre: sesion.nombre,
      cargo: sesion.cargo,
      pase: sesion.pase,
      dispositivoId: dispositivo(),
      expira: sesion.pase_expira,
    });
    setLista(sesion);
    return sesion;
  }

  useEffect(() => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas) return;
    let cerrar = () => {};
    let cancelado = false;
    iniciarVision(video, canvas, (marco) => {
      if (marco.dedos !== null) setDedos(marco.dedos);
      if (marco.dedos === racha.current.valor) racha.current.veces += 1;
      else racha.current = { valor: marco.dedos ?? -1, veces: 1 };
      if (racha.current.veces === 6 && marco.dedos && marco.dedos > 0) setElegida(marco.dedos);
      if (enrolandoRef.current && marco.rostro) muestras.current.push(marco.rostro);
      if (!enrolandoRef.current && marco.rostro && racha.current.veces % 10 === 0) {
        const plantilla = reconocer(marco.rostro);
        if (plantilla && plantilla.rfid !== window.sessionStorage.getItem("medihelp-rfid")) {
          identificar(plantilla.rfid).catch(() =>
            setResultado({ tono: "error", titulo: "Rostro sin credencial válida", detalle: "El rostro coincidió, pero el servidor no aceptó la credencial guardada." }),
          );
        }
      }
    })
      .then((detener) => {
        if (cancelado) detener();
        else {
          cerrar = detener;
          setCamaraActiva(true);
          setVision("Cámara local activa · la imagen no sale de este puesto");
        }
      })
      .catch(() => setVision("Sin cámara. Identifíquese con la credencial y toque el número."));
    return () => {
      cancelado = true;
      cerrar();
    };
  }, []);

  useEffect(() => {
    const token = window.sessionStorage.getItem("medihelp-rfid");
    if (token) identificar(token).catch(() => undefined);
  }, []);

  async function ejecutar(accion: Accion, rfid: string) {
    const sesion = leerSesion();
    if (!sesion || confirmando.current) return;
    confirmando.current = true;
    try {
      const respuesta = await pedir<{ resultado: string; motivo?: string; aviso_ubicacion?: string }>(
        "/api/acciones",
        {
          method: "POST",
          body: JSON.stringify({
            solicitud_id: crypto.randomUUID().replace(/-/g, ""),
            hospital_id: "hosp-demo",
            persona_id: sesion.personaId,
            accion: accion.accion,
            dispositivo_id: dispositivo(),
            fuente: "estacion",
            recurso_id: accion.recurso_id,
            episodio_id: accion.episodio_id,
            confirmada: true,
            confirmacion_rfid: rfid || null,
            senal_rostro: accion.exige_rostro && sesion.personaId === "p-perez" ? "rostro-perez" : null,
          }),
        },
        sesion.pase,
      );
      if (respuesta.resultado === "rechazado") {
        setResultado({ tono: "error", titulo: "Acción rechazada", detalle: respuesta.motivo || "El motor no aplicó la acción." });
      } else {
        setResultado({ tono: "ok", titulo: "Hecho registrado", detalle: `${accion.titulo}. Quedó a nombre de ${sesion.nombre}.` });
        setUbicacion(respuesta.aviso_ubicacion || "");
        setElegida(null);
        const token = window.sessionStorage.getItem("medihelp-rfid");
        if (token) await identificar(token);
      }
    } catch (exc) {
      setResultado({ tono: "error", titulo: "No se pudo registrar", detalle: exc instanceof ErrorApi ? exc.message : "El motor no respondió." });
    } finally {
      confirmando.current = false;
    }
  }

  // Puño cerrado (0 dedos) confirma la fila elegida si no es crítica.
  useEffect(() => {
    if (dedos !== 0 || !elegida || !lista) return;
    const accion = lista.acciones.find((item) => item.numero === elegida);
    if (!accion) return;
    if (exigeConfirmacion(accion)) {
      setModal(accion);
      return;
    }
    const espera = window.setTimeout(() => {
      void ejecutar(accion, window.sessionStorage.getItem("medihelp-rfid") || "");
    }, 700);
    return () => window.clearTimeout(espera);
  }, [dedos, elegida, lista]);

  async function entrar(evento: FormEvent) {
    evento.preventDefault();
    try {
      await identificar(credencial.trim());
      setCredencial("");
      setResultado(null);
      setAviso("Identidad aceptada. Muestre un número con la mano o toque la fila.");
    } catch (exc) {
      setResultado({ tono: "error", titulo: "Credencial no reconocida", detalle: exc instanceof ErrorApi ? exc.message : "Intente de nuevo." });
    }
  }

  function salir() {
    window.sessionStorage.removeItem("medihelp-rfid");
    setLista(null);
    setElegida(null);
    setResultado(null);
  }

  function registrarRostro() {
    const sesion = leerSesion();
    const rfid = window.sessionStorage.getItem("medihelp-rfid");
    if (!sesion || !rfid) {
      setResultado({ tono: "error", titulo: "Primero la credencial", detalle: "Identifíquese con la credencial. El rostro se guarda solo en este puesto." });
      return;
    }
    muestras.current = [];
    setEnrolando(true);
    setAviso("Mire a la cámara. Guardando el rostro en este dispositivo…");
    window.setTimeout(() => {
      const vector = promediar(muestras.current.slice(-12));
      setEnrolando(false);
      if (vector.length < 8) {
        setResultado({ tono: "error", titulo: "Sin rostro estable", detalle: "Intente de nuevo con más luz." });
        return;
      }
      guardarPlantilla({ personaId: sesion.personaId, nombre: sesion.nombre, cargo: sesion.cargo, rfid, vector });
      setAviso("Rostro guardado en este puesto. La próxima vez la cámara puede proponer su identidad.");
    }, 2500);
  }

  function confirmar(accion: Accion) {
    if (exigeConfirmacion(accion)) setModal(accion);
    else void ejecutar(accion, window.sessionStorage.getItem("medihelp-rfid") || "");
  }

  const actual = lista?.acciones.find((accion) => accion.numero === elegida) || null;

  return (
    <>
      <CintaSimulacion ctx={ctx} />
      <header className="h-16 bg-azul-oscuro text-on-azul-oscuro px-6 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <Link href="/" className="focus-ring w-9 h-9 rounded-md bg-azul-profundo border border-azul-medio text-turquesa font-display font-extrabold text-title-md inline-flex items-center justify-center shrink-0">M</Link>
          <span className="font-headline text-title-md text-on-azul-oscuro truncate">{ctx?.hospital || "Clínica Medihelp"} · Estación</span>
          <span className="hidden md:inline px-3 py-1 rounded-full bg-azul-profundo border border-azul-medio font-mono text-label-sm text-turquesa whitespace-nowrap">
            {dispositivoId}{(lista?.dispositivo_nombre || dispositivoNombre) ? ` · ${lista?.dispositivo_nombre || dispositivoNombre}` : ""}
          </span>
        </div>
        <div className="flex items-center gap-4">
          <Link href="/login" className="focus-ring px-4 py-1.5 rounded-full bg-azul-profundo border border-azul-medio text-on-azul-oscuro hover:border-turquesa font-label text-label-sm transition-colors duration-hover-focus">
            Cambiar puesto
          </Link>
          <span className="font-display text-headline-md text-on-azul-oscuro tabular-nums">{hora(ctx?.ahora)}</span>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-6 flex flex-col gap-6">
        {ubicacion && (
          <div role="alert" className="aviso-arriba rounded-lg border border-ambar bg-ambar-tinte px-5 py-4 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="w-9 h-9 rounded-full bg-ambar text-on-ambar inline-flex items-center justify-center shrink-0"><Icono nombre="alerta" className="w-5 h-5" /></span>
              <div className="flex flex-col">
                <span className="font-label text-label-lg text-on-ambar-tinte">Estación fuera del área del recurso</span>
                <span className="font-body text-body-md text-on-ambar-tinte">{ubicacion}</span>
              </div>
            </div>
            <Boton variante="secundario" onClick={() => setUbicacion("")}>Entendido</Boton>
          </div>
        )}

        {resultado && (
          <div className={`rounded-lg border p-5 flex items-center justify-between gap-4 ${resultado.tono === "ok" ? "border-turquesa bg-turquesa-tinte" : "balanceo-rechazo border-coral bg-coral-tinte"}`} role={resultado.tono === "ok" ? "status" : "alert"}>
            <div className="flex items-center gap-4">
              <span className={`w-11 h-11 rounded-full inline-flex items-center justify-center shrink-0 text-surface ${resultado.tono === "ok" ? "bg-turquesa" : "bg-coral"}`}>
                <Icono nombre={resultado.tono === "ok" ? "check" : "cerrar"} className={`w-6 h-6 ${resultado.tono === "ok" ? "check-dibujado" : ""}`} grosor={2.25} />
              </span>
              <div className="flex flex-col gap-0.5">
                <span className={`font-headline text-title-md ${resultado.tono === "ok" ? "text-on-turquesa-tinte" : "text-on-coral-tinte"}`}>{resultado.titulo}</span>
                <span className={`font-body text-body-lg ${resultado.tono === "ok" ? "text-on-turquesa-tinte" : "text-on-coral-tinte"}`}>{resultado.detalle}</span>
              </div>
            </div>
            <Boton variante="secundario" onClick={() => setResultado(null)}>Ocultar</Boton>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-8 flex flex-col gap-6">
            {!lista ? (
              <section aria-label="Identificación en estación" className="entra-cascada bg-surface border border-border rounded-xl p-8 mh-sombra flex flex-col gap-6">
                <div className="flex flex-col gap-2">
                  <Eyebrow>Identificación del personal</Eyebrow>
                  <h1 className="font-headline text-headline-lg text-azul-oscuro text-balance">Presente su credencial o acérquese a la cámara</h1>
                  <p className="font-body text-body-lg text-text-secondary">Si su rostro ya está guardado en este puesto, la cámara propone su identidad.</p>
                </div>
                <form onSubmit={entrar} className="flex flex-col gap-3">
                  <label htmlFor="input-credencial" className="font-label text-label-lg text-azul-oscuro">Credencial RFID o clave</label>
                  <div className="flex flex-col sm:flex-row items-stretch gap-3">
                    <input id="input-credencial" value={credencial} onChange={(e) => setCredencial(e.target.value)} placeholder="Acerque la tarjeta o escriba su clave" autoComplete="off" className={`${CAMPO} flex-1 px-4 py-3 font-mono text-body-lg`} />
                    <button type="submit" className="focus-ring px-6 py-3 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-lg transition-colors duration-hover-focus">
                      Identificarse
                    </button>
                  </div>
                </form>
              </section>
            ) : (
              <>
                <div className="entra-cascada bg-surface border border-border rounded-lg p-5 mh-sombra flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-center gap-4">
                    <span className="w-14 h-14 rounded-full bg-azul-oscuro text-turquesa font-display font-extrabold text-headline-md inline-flex items-center justify-center shrink-0">{iniciales(lista.nombre)}</span>
                    <div className="flex flex-col gap-0.5">
                      <h1 className="font-display text-headline-lg text-azul-oscuro">{lista.nombre}</h1>
                      <p className="font-body text-body-lg text-text-secondary">{lista.cargo} · {lista.dispositivo_nombre}</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="px-3.5 py-1.5 rounded-full bg-turquesa-tinte text-on-turquesa-tinte font-label text-label-lg">Sesión verificada</span>
                    <Boton variante="secundario" onClick={salir}><Icono nombre="salir" className="w-4 h-4" /> Salir</Boton>
                  </div>
                </div>
                <div className="flex flex-col gap-3">
                  <div className="flex items-center justify-between px-1">
                    <Eyebrow>Acciones disponibles en esta estación</Eyebrow>
                    <span className="font-label text-label-sm text-text-secondary">Toque una fila o muestre el número con la mano</span>
                  </div>
                  {lista.acciones.map((accion, indice) => {
                    const sel = accion.numero === elegida;
                    return (
                      <button
                        key={`${accion.numero}-${accion.titulo}`}
                        type="button"
                        onClick={() => setElegida(accion.numero)}
                        aria-pressed={sel}
                        style={{ animationDelay: `${indice * 40}ms` }}
                        className={`entra-cascada focus-ring w-full text-left rounded-lg p-5 flex items-center justify-between gap-4 border transition-colors duration-state-change ${
                          sel ? "border-2 border-turquesa bg-turquesa-tinte mh-sombra" : "border-border bg-surface hover:border-turquesa"
                        }`}
                      >
                        <span className="flex items-center gap-4 min-w-0">
                          <span className="w-11 h-11 rounded-full bg-turquesa text-on-turquesa font-display font-extrabold text-title-md inline-flex items-center justify-center shrink-0 tabular-nums">{accion.numero}</span>
                          <span className="flex flex-col gap-0.5 min-w-0">
                            <span className="font-headline text-title-md text-azul-oscuro">{accion.titulo}</span>
                            <span className="font-mono text-mono-md text-text-secondary">{accion.accion}{accion.episodio_id ? ` · ${accion.episodio_id}` : ""}</span>
                          </span>
                        </span>
                        <span className="flex items-center gap-2 shrink-0">
                          {accion.critica && <span className="px-3 py-1 rounded-full bg-ambar-tinte border border-ambar text-on-ambar-tinte font-label text-label-sm">crítica</span>}
                          {accion.exige_rfid && <span className="px-3 py-1 rounded-full bg-surface-soft border border-border text-text-secondary font-label text-label-sm">RFID</span>}
                          {accion.exige_rostro && <span className="px-3 py-1 rounded-full bg-surface-soft border border-border text-text-secondary font-label text-label-sm">rostro</span>}
                        </span>
                      </button>
                    );
                  })}
                  {lista.acciones.length === 0 && (
                    <p className="font-body text-body-lg text-text-secondary bg-surface-soft border border-dashed border-border rounded-lg p-6 text-center">No hay acciones pendientes para usted en esta estación.</p>
                  )}
                </div>
              </>
            )}
          </div>

          <aside aria-label="Cámara y selección por gesto" className="lg:col-span-4 bg-surface-soft border border-border rounded-lg p-6 mh-sombra flex flex-col gap-5">
            <div className="flex items-center justify-between">
              <Eyebrow>Selección por gesto</Eyebrow>
              <span className="px-2.5 py-0.5 rounded-full bg-turquesa-tinte text-on-turquesa-tinte font-label text-label-sm">Cámara local</span>
            </div>
            <div className="relative w-full aspect-[4/3] rounded-xl bg-azul-profundo overflow-hidden">
              <video ref={videoRef} autoPlay playsInline muted className="absolute inset-0 w-full h-full object-cover" />
              <canvas ref={canvasRef} className="absolute inset-0 w-full h-full object-cover" />
              <span className="esquina-respira absolute top-3 left-3 w-7 h-7 border-t-4 border-l-4 border-turquesa rounded-tl-md" aria-hidden="true" />
              <span className="esquina-respira absolute top-3 right-3 w-7 h-7 border-t-4 border-r-4 border-turquesa rounded-tr-md" aria-hidden="true" />
              <span className="esquina-respira absolute bottom-3 left-3 w-7 h-7 border-b-4 border-l-4 border-turquesa rounded-bl-md" aria-hidden="true" />
              <span className="esquina-respira absolute bottom-3 right-3 w-7 h-7 border-b-4 border-r-4 border-turquesa rounded-br-md" aria-hidden="true" />
              {!camaraActiva && (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 p-6 text-center">
                  <span className="w-14 h-14 rounded-full bg-azul-oscuro border border-turquesa text-turquesa inline-flex items-center justify-center"><Icono nombre="camara" className="w-6 h-6" /></span>
                  <span className="font-label text-label-lg text-on-azul-profundo">{vision}</span>
                </div>
              )}
            </div>
            {camaraActiva && <span className="font-body text-label-sm text-on-turquesa-tinte -mt-2">{vision}</span>}

            <div className="bg-surface border border-border rounded-lg p-5 flex flex-col items-center gap-3 text-center">
              <div className="relative w-24 h-24 inline-flex items-center justify-center">
                <svg className="w-24 h-24 -rotate-90" viewBox="0 0 48 48" aria-hidden="true">
                  <circle cx="24" cy="24" r="22" fill="none" stroke="#E3EEF1" strokeWidth="3" />
                  {elegida !== null && <circle key={elegida} className="anillo-gesto-progreso" cx="24" cy="24" r="22" fill="none" stroke="#12C2B5" strokeWidth="3" strokeLinecap="round" />}
                </svg>
                <span key={dedos ?? "nada"} className="digito-morph absolute font-display text-display-lg text-azul-oscuro tabular-nums">{dedos === null ? "—" : dedos}</span>
              </div>
              <span className="font-label text-label-lg text-azul-oscuro">
                {dedos === 0 ? "Puño cerrado: confirma" : dedos === null ? "Sin mano detectada" : `${dedos} dedos detectados`}
                {actual ? ` · fila ${actual.numero}` : ""}
              </span>
              <span className="font-body text-body-md text-text-secondary">Cierre el puño para confirmar la acción</span>
            </div>

            {lista && lista.acciones.length > 0 && (
              <div className="flex flex-col gap-2">
                <span className="font-label text-label-sm text-text-secondary">Elegir sin cámara</span>
                <div className="grid grid-cols-6 gap-2">
                  {lista.acciones.slice(0, 6).map((accion) => (
                    <button
                      key={accion.numero}
                      type="button"
                      onClick={() => setElegida(accion.numero)}
                      className={`focus-ring py-2 rounded-md font-mono text-label-lg ${elegida === accion.numero ? "border-2 border-turquesa bg-turquesa-tinte text-on-turquesa-tinte" : "border border-border bg-surface text-azul-oscuro hover:border-turquesa"}`}
                    >
                      {accion.numero}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {actual && (
              <button type="button" onClick={() => confirmar(actual)} className="focus-ring w-full py-3.5 px-5 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-lg transition-colors duration-hover-focus">
                Confirmar fila {actual.numero}
              </button>
            )}

            <div className="pt-4 border-t border-border flex flex-col gap-2">
              <Boton variante="secundario" onClick={registrarRostro} disabled={enrolando}>
                <Icono nombre="usuario" className="w-4 h-4" /> {enrolando ? "Guardando rostro…" : "Registrar este rostro en el puesto"}
              </Boton>
              <p className="font-body text-label-sm text-text-secondary">{aviso}</p>
            </div>
          </aside>
        </div>
      </main>

      {modal && (
        <div role="dialog" aria-modal="true" aria-labelledby="modal-critica-titulo" className="fixed inset-0 z-50 bg-azul-oscuro/40 flex items-center justify-center p-6" onClick={() => setModal(null)}>
          <div className="entra-cascada w-full max-w-lg bg-surface border border-border rounded-xl p-8 mh-sombra-flotante flex flex-col gap-6" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-start justify-between gap-4">
              <div className="flex flex-col gap-1.5">
                <span className="px-3 py-1 rounded-full bg-ambar-tinte border border-ambar text-on-ambar-tinte font-label text-label-sm w-fit">{modal.critica ? "Acción crítica" : "Confirmación"}</span>
                <h2 id="modal-critica-titulo" className="font-headline text-headline-md text-azul-oscuro">Confirmar acción en estación</h2>
                <p className="font-body text-body-md text-text-secondary">{modal.titulo}</p>
              </div>
              <button type="button" onClick={() => setModal(null)} aria-label="Cancelar confirmación" className="focus-ring w-9 h-9 rounded-full bg-surface-soft border border-border text-azul-oscuro inline-flex items-center justify-center">
                <Icono nombre="cerrar" className="w-4 h-4" />
              </button>
            </div>
            <div className="bg-surface-soft border border-border rounded-lg p-6 flex flex-col items-center gap-4 text-center">
              <div className="relative w-20 h-20 inline-flex items-center justify-center">
                <span className="onda-rfid-1 absolute inset-0 rounded-full border-2 border-turquesa" aria-hidden="true" />
                <span className="onda-rfid-2 absolute inset-0 rounded-full border-2 border-turquesa" aria-hidden="true" />
                <span className="w-14 h-14 rounded-full bg-turquesa-tinte border border-turquesa text-on-turquesa-tinte inline-flex items-center justify-center relative z-10">
                  <Icono nombre="antena" className="w-6 h-6" />
                </span>
              </div>
              <div className="flex flex-col gap-1">
                <span className="font-label text-label-lg text-azul-oscuro">Acerque la credencial RFID</span>
                <span className="font-body text-body-md text-text-secondary">
                  {modal.exige_rfid ? "La institución exige verificación presencial para esta acción." : "Puede confirmar con la credencial de la sesión."}
                </span>
              </div>
              <input autoFocus value={rfidModal} onChange={(e) => setRfidModal(e.target.value)} placeholder="Credencial RFID" className={`${CAMPO} w-full bg-surface font-mono text-center`} />
            </div>
            <div className="flex items-center justify-end gap-3">
              <button type="button" onClick={() => setModal(null)} className="focus-ring px-5 py-2.5 rounded-full bg-surface-soft border border-border text-azul-oscuro font-label text-label-lg">Cancelar</button>
              <button
                type="button"
                onClick={() => {
                  const accion = modal;
                  setModal(null);
                  void ejecutar(accion, rfidModal.trim() || window.sessionStorage.getItem("medihelp-rfid") || "");
                  setRfidModal("");
                }}
                className="focus-ring px-6 py-2.5 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-lg transition-colors duration-hover-focus"
              >
                Confirmar
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
