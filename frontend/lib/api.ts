export const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export class ErrorApi extends Error {
  constructor(mensaje: string) {
    super(mensaje);
  }
}

export async function pedir<T>(ruta: string, init: RequestInit = {}, pase?: string | null): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (pase) headers.set("X-Pase", pase);
  const respuesta = await fetch(`${API}${ruta}`, { ...init, headers, cache: "no-store" });
  const texto = await respuesta.text();
  const cuerpo = texto ? JSON.parse(texto) : null;
  if (!respuesta.ok) {
    throw new ErrorApi(cuerpo?.mensaje || "El motor no completó la solicitud.");
  }
  return cuerpo as T;
}
