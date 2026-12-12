import { ErrorApi, pedir } from "./api";
import { leerSesion } from "./sesion";

export type Recomendacion = {
  id: string;
  tipo?: string;
  accion_propuesta: string;
  motivo: string;
  beneficio: string;
  riesgos: string;
  impacto: string;
  confianza: number;
  recursos: { codigo?: string; recurso_id?: string }[] | null;
  episodio_id?: string | null;
  calculado_en?: string;
};

export function cargarCola() {
  return pedir<Recomendacion[]>("/api/decisiones");
}

// Aprueba o rechaza una recomendación a nombre de la sesión abierta en este navegador.
export async function decidir(id: string, aprobar: boolean): Promise<{ ok: boolean; mensaje: string }> {
  const sesion = leerSesion();
  if (!sesion) {
    return { ok: false, mensaje: "Identifíquese con una credencial de gestión para decidir." };
  }
  try {
    await pedir(`/api/decisiones/${id}`, { method: "POST", body: JSON.stringify({ aprobar, dispositivo_id: "torre-muro" }) }, sesion.pase);
    return {
      ok: true,
      mensaje: aprobar ? `Aprobada por ${sesion.nombre}. El núcleo registró el hecho.` : `Rechazada por ${sesion.nombre}. Ningún gemelo cambió.`,
    };
  } catch (exc) {
    return { ok: false, mensaje: exc instanceof ErrorApi ? exc.message : "No se pudo decidir." };
  }
}
