import { useEffect, useRef } from "react";
import { API } from "./api";

export type MensajeFlujo = {
  tipo: string;
  hospital_id?: string;
  recurso_id?: string | null;
  episodio_id?: string | null;
  accion?: string;
  estado?: string | null;
};

// Suscripción al flujo en vivo del motor (Server-Sent Events). Devuelve si está conectado vía callback.
export function useFlujo(alMensaje: (mensaje: MensajeFlujo) => void, alEstado?: (conectado: boolean) => void) {
  const cb = useRef(alMensaje);
  const cbEstado = useRef(alEstado);
  cb.current = alMensaje;
  cbEstado.current = alEstado;

  useEffect(() => {
    if (typeof EventSource !== "function") return;
    let fuente: EventSource | null = null;
    let reintento: number | undefined;
    let cerrado = false;

    const abrir = () => {
      fuente = new EventSource(`${API}/api/torre/flujo`);
      fuente.onopen = () => cbEstado.current?.(true);
      fuente.onmessage = (evento) => {
        try {
          cb.current(JSON.parse(evento.data) as MensajeFlujo);
        } catch {
          /* mensaje no JSON: se ignora */
        }
      };
      fuente.onerror = () => {
        cbEstado.current?.(false);
        fuente?.close();
        if (!cerrado) reintento = window.setTimeout(abrir, 5000);
      };
    };
    abrir();
    return () => {
      cerrado = true;
      window.clearTimeout(reintento);
      fuente?.close();
    };
  }, []);
}
