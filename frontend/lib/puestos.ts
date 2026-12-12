import { pedir } from "./api";

export type Puesto = { codigo: string; titulo: string; detalle: string; destino: string };

const FIJOS_INICIO: Puesto[] = [
  { codigo: "torre-muro", titulo: "Torre del turno", detalle: "Gestión de cupos y jefatura de turno", destino: "/control" },
];

const FIJOS_FIN: Puesto[] = [
  { codigo: "inteligencia", titulo: "Inteligencia", detalle: "Pronóstico, escenarios y decisión", destino: "/inteligencia" },
  { codigo: "institucion", titulo: "Institución", detalle: "Personal, responsabilidades y reglas", destino: "/control/institucion" },
  { codigo: "laboratorio", titulo: "Laboratorio de pruebas", detalle: "Simulación de jornadas y recorridos", destino: "/laboratorio" },
];

// Lista de puestos: la torre, las estaciones registradas en el motor y los sistemas de análisis.
export async function cargarPuestos(): Promise<Puesto[]> {
  let estaciones: { id: string; nombre: string; area: string | null }[] = [];
  try {
    estaciones = await pedir("/api/estaciones");
  } catch {
    estaciones = [];
  }
  const propias = estaciones
    .filter((e) => e.id !== "torre-muro")
    .map((e) => ({ codigo: e.id, titulo: e.nombre, detalle: e.area || "Punto de atención", destino: `/estacion?dispositivo=${encodeURIComponent(e.id)}` }));
  return [...FIJOS_INICIO, ...propias, ...FIJOS_FIN];
}

export function destinoDeCodigo(codigo: string, puestos: Puesto[]) {
  const limpio = codigo.trim();
  const conocido = puestos.find((p) => p.codigo.toLowerCase() === limpio.toLowerCase());
  if (conocido) return conocido.destino;
  if (/^torre$/i.test(limpio)) return "/control";
  if (/^inteligencia$/i.test(limpio)) return "/inteligencia";
  return `/estacion?dispositivo=${encodeURIComponent(limpio)}`;
}
