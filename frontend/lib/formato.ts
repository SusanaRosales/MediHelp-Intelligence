// Formatos y colores compartidos por las pantallas.

export function hora(iso?: string | null) {
  if (!iso) return "—";
  return new Date(iso).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit", hour12: false });
}

export function fechaHora(iso?: string | null) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("es-CO", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", hour12: false });
}

export function fechaLarga(iso?: string | null) {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString("es-CO", { day: "numeric", month: "short", year: "numeric" });
}

export function duracion(minutos: number) {
  const m = Math.round(minutos);
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  const resto = m % 60;
  return resto ? `${h} h ${resto} min` : `${h} h`;
}

export function pct(valor: number) {
  return `${Math.round(valor * 100)} %`;
}

export function iniciales(nombre?: string | null) {
  if (!nombre) return "—";
  const partes = nombre.replace(/^(dr|dra)\.?\s+/i, "").split(/\s+/).filter(Boolean);
  return ((partes[0]?.[0] || "") + (partes[1]?.[0] || "")).toUpperCase();
}

const TILDES: Record<string, string> = {
  manana: "mañana", porteria: "portería", admision: "admisión", preparacion: "preparación", quirofano: "quirófano",
  quirofanos: "quirófanos", cirugia: "cirugía", observacion: "observación", pediatrica: "pediátrica", pediatria: "pediatría",
  ginecologia: "ginecología", anestesiologia: "anestesiología", recuperacion: "recuperación", facturacion: "facturación",
  hospitalizacion: "hospitalización", habitacion: "habitación", uci: "UCI", recepcion: "recepción", inspeccion: "inspección",
  transicion: "transición", ultima: "última", ultimo: "último",
};

export function legible(texto?: string | null) {
  if (!texto) return "";
  const limpio = texto
    .replaceAll("_", " ")
    .replace(/[A-Za-z]+/g, (palabra) => {
      const con = TILDES[palabra.toLowerCase()];
      if (!con) return palabra;
      return palabra[0] === palabra[0].toUpperCase() ? con.charAt(0).toUpperCase() + con.slice(1) : con;
    });
  return limpio.charAt(0).toUpperCase() + limpio.slice(1);
}

// Familia de color de un estado de gemelo (cama, quirófano, personal, equipo).
export type Tono = "turquesa" | "azul" | "ambar" | "coral" | "gris";

export function tonoEstado(estado: string): Tono {
  if (estado === "disponible") return "turquesa";
  if (["ocupada", "reservada", "programado", "en_preparacion", "en_cirugia", "en_recuperacion", "asignado", "en_atencion"].includes(estado)) return "azul";
  if (["pendiente_limpieza", "en_limpieza", "pendiente_inspeccion"].includes(estado)) return "ambar";
  if (["bloqueada", "en_mantenimiento", "fuera_de_servicio"].includes(estado)) return "coral";
  return "gris";
}

export const CELDA: Record<Tono, string> = {
  turquesa: "bg-turquesa-tinte text-on-turquesa-tinte border-turquesa",
  azul: "bg-azul-tinte text-on-azul-tinte border-azul-medio",
  ambar: "bg-ambar-tinte text-on-ambar-tinte border-ambar",
  coral: "bg-coral-tinte text-on-coral-tinte border-coral",
  gris: "bg-surface-soft text-text-primary border-gris",
};

export const PUNTO: Record<Tono, string> = {
  turquesa: "bg-turquesa",
  azul: "bg-azul-medio",
  ambar: "bg-ambar",
  coral: "bg-coral",
  gris: "bg-gris",
};

// Posición (0–100 %) de una ocupación en una escala horizontal [desde, hasta].
export function posicion(valor: number, desde = 0.6, hasta = 1) {
  return `${Math.min(100, Math.max(0, ((valor - desde) / (hasta - desde)) * 100))}%`;
}
