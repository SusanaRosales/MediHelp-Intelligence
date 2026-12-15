export type Sesion = {
  personaId: string;
  nombre: string;
  cargo: string;
  pase: string;
  dispositivoId: string;
  expira: string;
  puedeAdministrar?: boolean;
};

const CLAVE = "medihelp-sesion";

export function leerSesion(): Sesion | null {
  if (typeof window === "undefined") return null;
  const crudo = window.localStorage.getItem(CLAVE);
  if (!crudo) return null;
  try {
    return JSON.parse(crudo) as Sesion;
  } catch {
    return null;
  }
}

export function guardarSesion(sesion: Sesion) {
  window.localStorage.setItem(CLAVE, JSON.stringify(sesion));
}

export function cerrarSesion() {
  window.localStorage.removeItem(CLAVE);
}

export function destinoDe(cargo: string) {
  const texto = cargo.toLowerCase();
  if (texto.includes("crue")) return "/cupo";
  if (texto.includes("administr") || texto.includes("analista")) return "/institucion";
  if (texto.includes("gesti") || texto.includes("jefatura")) return "/torre";
  return "/estacion";
}
