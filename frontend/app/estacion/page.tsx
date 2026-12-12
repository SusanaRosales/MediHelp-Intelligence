"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { ErrorApi, pedir } from "../../lib/api";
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

export default function Estacion() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const racha = useRef({ valor: -2, veces: 0 });
  const muestras = useRef<number[][]>([]);
  const confirmando = useRef(false);
  const [dedos, setDedos] = useState<number | null>(null);
  const [elegida, setElegida] = useState<number | null>(null);
  const [lista, setLista] = useState<Lista | null>(null);
  const [credencial, setCredencial] = useState("");
  const [aviso, setAviso] = useState("La cámara cuenta los dedos. Un número que no está en la lista no hace nada.");
  const [error, setError] = useState("");
  const [vision, setVision] = useState("Abriendo la cámara…");
  const [enrolando, setEnrolando] = useState(false);
  const enrolandoRef = useRef(false);
  enrolandoRef.current = enrolando;

  const dispositivo = () => new URLSearchParams(window.location.search).get("dispositivo") || "est-bloque";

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
    setError("");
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
          identificar(plantilla.rfid).catch(() => setError("El rostro coincidió, pero el servidor no aceptó la credencial guardada."));
        }
      }
    })
      .then((detener) => {
        if (cancelado) detener();
        else {
          cerrar = detener;
          setVision("Cámara activa. La imagen no sale de este puesto.");
        }
      })
      .catch(() => setVision("Sin cámara. Puede identificarse con la credencial y tocar el número."));
    return () => {
      cancelado = true;
      cerrar();
    };
  }, []);

  useEffect(() => {
    const token = window.sessionStorage.getItem("medihelp-rfid");
    if (token) identificar(token).catch(() => undefined);
  }, []);

  function accionElegida() {
    return lista?.acciones.find((accion) => accion.numero === elegida) || null;
  }

  async function ejecutar(accion: Accion, rfid: string) {
    const sesion = leerSesion();
    if (!sesion || confirmando.current) return;
    confirmando.current = true;
    try {
      const resultado = await pedir<{ resultado: string; motivo?: string; aviso_ubicacion?: string }>(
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
      setAviso(resultado.resultado === "rechazado" ? (resultado.motivo || "Rechazada.") : (resultado.aviso_ubicacion || "Quedó registrada."));
      setError(resultado.resultado === "rechazado" ? (resultado.motivo || "") : "");
      if (resultado.resultado !== "rechazado") {
        const token = window.sessionStorage.getItem("medihelp-rfid");
        if (token) await identificar(token);
      }
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo registrar.");
    } finally {
      confirmando.current = false;
    }
  }

  useEffect(() => {
    if (dedos !== 0 || !elegida || !lista) return;
    const accion = lista.acciones.find((item) => item.numero === elegida);
    if (!accion || accion.critica || accion.exige_rfid || accion.exige_rostro) return;
    const espera = window.setTimeout(() => {
      void ejecutar(accion, window.sessionStorage.getItem("medihelp-rfid") || "");
      setElegida(null);
    }, 700);
    return () => window.clearTimeout(espera);
  }, [dedos, elegida, lista]);

  async function entrar(evento: FormEvent) {
    evento.preventDefault();
    try {
      await identificar(credencial.trim());
      setAviso("Identidad aceptada. Muestre un número con la mano o tóquelo.");
    } catch (exc) {
      setError(exc instanceof ErrorApi ? exc.message : "Credencial no reconocida.");
    }
  }

  function registrarRostro() {
    const sesion = leerSesion();
    const rfid = window.sessionStorage.getItem("medihelp-rfid");
    if (!sesion || !rfid) {
      setError("Primero identifíquese con la credencial. El rostro se guarda solo en este puesto.");
      return;
    }
    muestras.current = [];
    setEnrolando(true);
    setAviso("Mire a la cámara. Guardando el rostro en este dispositivo…");
    window.setTimeout(() => {
      const vector = promediar(muestras.current.slice(-12));
      setEnrolando(false);
      if (vector.length < 8) {
        setError("No hubo un rostro estable. Intente de nuevo con más luz.");
        return;
      }
      guardarPlantilla({ personaId: sesion.personaId, nombre: sesion.nombre, cargo: sesion.cargo, rfid, vector });
      setAviso("Rostro guardado en este puesto. La próxima vez la cámara puede proponer su identidad.");
      setError("");
    }, 2500);
  }

  const actual = accionElegida();

  return (
    <main className="puesto">
      <section className="visor">
        <video ref={videoRef} autoPlay playsInline muted />
        <canvas ref={canvasRef} />
        <div className="lectura">
          <strong>{dedos === null ? "—" : dedos}</strong>
          <span>{dedos === 0 ? "puño: confirma" : "dedos"}</span>
        </div>
        <p className="vision-estado">{vision}</p>
      </section>
      <section className="panel-acciones">
        <p className="kicker">{lista?.dispositivo_nombre || "Estación"}</p>
        <h1>{lista?.nombre || "Sin identificar"}</h1>
        <p className="rol">{lista?.cargo || "Presente la credencial o un rostro ya guardado en este puesto."}</p>
        {(lista?.acciones || []).map((accion) => (
          <button
            key={`${accion.numero}-${accion.titulo}`}
            className={elegida === accion.numero ? "accion activa" : "accion"}
            onClick={() => setElegida(accion.numero)}
          >
            <span className="num">{accion.numero}</span>
            <span>{accion.titulo}</span>
          </button>
        ))}
        {actual && (
          <div className="confirmacion-puesto">
            <p>Seleccionada: {actual.titulo}. {actual.exige_rfid || actual.critica ? "Confirme con la credencial." : "Cierre el puño o pulse confirmar."}</p>
            {(actual.exige_rfid || actual.critica || actual.exige_rostro) && (
              <input value={credencial} onChange={(e) => setCredencial(e.target.value)} placeholder="RFID" />
            )}
            <button className="btn" onClick={() => ejecutar(actual, credencial || window.sessionStorage.getItem("medihelp-rfid") || "")}>Confirmar</button>
          </div>
        )}
        {!lista && (
          <form className="identificar" onSubmit={entrar}>
            <input value={credencial} onChange={(e) => setCredencial(e.target.value)} placeholder="rfid-perez" />
            <button className="btn" type="submit">Identificarse</button>
          </form>
        )}
        <button className="btn claro" type="button" onClick={registrarRostro}>Registrar este rostro en el puesto</button>
        <p>{aviso}</p>
        {error && <p className="error">{error}</p>}
      </section>
    </main>
  );
}
