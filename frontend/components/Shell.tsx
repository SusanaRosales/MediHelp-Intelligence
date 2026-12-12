"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { pedir } from "../lib/api";
import { fechaLarga, hora, iniciales } from "../lib/formato";
import { cerrarSesion, leerSesion, Sesion } from "../lib/sesion";
import { Icono, NombreIcono } from "./Icono";

export type Contexto = {
  hospital: string;
  es_simulacion: boolean;
  ahora: string;
  turno: string;
  ocupacion: { porcentaje_entero: number; ocupadas: number; denominador: number };
  meta: number;
};

const NAV: { href: string; nombre: string; icono: NombreIcono; titulo: string; tambien?: string[] }[] = [
  { href: "/control", nombre: "Torre", icono: "torre", titulo: "Torre de control" },
  { href: "/control/gemelos", nombre: "Gemelos", icono: "gemelos", titulo: "Gemelos digitales", tambien: ["/control/gemelo"] },
  { href: "/control/recorridos", nombre: "Recorrido", icono: "reloj", titulo: "Recorrido del paciente", tambien: ["/control/episodio"] },
  { href: "/control/cupo", nombre: "Cupo", icono: "cama", titulo: "Cupo de urgencia" },
  { href: "/estacion", nombre: "Estación", icono: "estacion", titulo: "Estación" },
  { href: "/inteligencia", nombre: "Inteligencia", icono: "grafica", titulo: "Inteligencia y escenarios" },
  { href: "/control/institucion", nombre: "Institución", icono: "institucion", titulo: "Institución y administración" },
  { href: "/laboratorio", nombre: "Laboratorio", icono: "laboratorio", titulo: "Laboratorio de pruebas" },
];

function activa(ruta: string) {
  let mejor = NAV[0];
  let largo = -1;
  for (const item of NAV) {
    for (const prefijo of [item.href, ...(item.tambien || [])]) {
      const coincide = ruta === prefijo || ruta.startsWith(`${prefijo}/`);
      if (coincide && prefijo.length > largo) {
        mejor = item;
        largo = prefijo.length;
      }
    }
  }
  return mejor;
}

export function CintaSimulacion({ ctx }: { ctx: Contexto | null }) {
  if (!ctx?.es_simulacion) return null;
  return (
    <div className="shrink-0 z-40 bg-ambar-tinte border-b border-border px-6 py-1.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-ambar inline-block" aria-hidden="true" />
          <span className="font-label text-label-sm text-on-ambar-tinte tracking-wide uppercase">Simulación · datos sintéticos</span>
        </div>
        <span className="hidden sm:inline font-mono text-mono-md text-on-ambar-tinte tabular-nums">
          {ctx.hospital} · {fechaLarga(ctx.ahora)} · America/Bogota
        </span>
      </div>
    </div>
  );
}

export function useContexto(intervalo = 15000) {
  const [ctx, setCtx] = useState<Contexto | null>(null);
  useEffect(() => {
    const cargar = () => pedir<Contexto>("/api/contexto").then(setCtx).catch(() => setCtx(null));
    cargar();
    const id = window.setInterval(cargar, intervalo);
    return () => window.clearInterval(id);
  }, [intervalo]);
  return ctx;
}

export function Shell({ children }: { children: ReactNode }) {
  const ruta = usePathname();
  const router = useRouter();
  const ctx = useContexto();
  const [sesion, setSesion] = useState<Sesion | null>(null);
  const actual = activa(ruta);

  useEffect(() => {
    setSesion(leerSesion());
  }, [ruta]);

  function salir() {
    cerrarSesion();
    setSesion(null);
    router.push("/login");
  }

  return (
    <div className="h-screen flex flex-col">
      <CintaSimulacion ctx={ctx} />
      <div className="flex-1 min-h-0 flex">
        <aside aria-label="Navegación del sistema" className="hidden lg:flex w-[260px] shrink-0 bg-surface border-r border-border flex-col justify-between p-5 overflow-y-auto">
          <div className="flex flex-col gap-8">
            <Link href="/" className="focus-ring flex items-center gap-3 px-2 rounded-md">
              <span className="w-10 h-10 rounded-md bg-azul-oscuro text-turquesa font-display font-extrabold text-title-md inline-flex items-center justify-center shrink-0">M</span>
              <span className="flex flex-col">
                <span className="font-headline text-title-md text-azul-oscuro leading-tight">Medihelp</span>
                <span className="font-label text-label-sm text-text-secondary">Capacidad clínica</span>
              </span>
            </Link>
            <nav className="relative flex flex-col gap-1.5" aria-label="Módulos">
              {NAV.map((item) => {
                const sel = item.href === actual.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={sel ? "page" : undefined}
                    className={`relative focus-ring flex items-center gap-3 px-3.5 py-2.5 rounded-full font-label text-label-lg transition-colors duration-hover-focus ease-hover-focus ${
                      sel ? "bg-turquesa-tinte text-on-turquesa-tinte" : "text-text-secondary hover:bg-surface-soft hover:text-azul-oscuro"
                    }`}
                  >
                    {sel && <span className="absolute -left-5 top-1.5 bottom-1.5 w-[3px] rounded-full bg-turquesa" aria-hidden="true" />}
                    <Icono nombre={item.icono} className="w-5 h-5 shrink-0" />
                    <span>{item.nombre}</span>
                  </Link>
                );
              })}
            </nav>
          </div>
          <div className="flex flex-col gap-2.5 pt-6 border-t border-border">
            {sesion ? (
              <button type="button" onClick={salir} className="focus-ring w-full px-4 py-2 rounded-full bg-surface-soft text-text-secondary border border-border hover:border-turquesa font-label text-label-sm inline-flex items-center justify-center gap-2 transition-colors duration-hover-focus">
                <Icono nombre="salir" className="w-4 h-4" /> Cerrar sesión
              </button>
            ) : null}
            <Link href="/login" className="focus-ring w-full px-4 py-2.5 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-sm text-center transition-colors duration-hover-focus">
              Cambiar puesto
            </Link>
          </div>
        </aside>

        <div className="flex-1 flex flex-col min-w-0 min-h-0 bg-surface">
          <header className="h-16 bg-azul-oscuro text-on-azul-oscuro px-6 flex items-center justify-between gap-6 shrink-0">
            <div className="flex items-center gap-4 min-w-0">
              <h1 className="font-headline text-title-md text-on-azul-oscuro truncate">
                {ctx?.hospital || "Clínica Medihelp"} · {actual.titulo}
              </h1>
              {ctx?.turno && (
                <span className="hidden md:inline px-3 py-1 rounded-full bg-azul-profundo border border-azul-medio font-label text-label-sm text-on-azul-oscuro whitespace-nowrap">
                  Turno {ctx.turno}
                </span>
              )}
              <span className="hidden md:inline-flex items-center gap-2 px-3 py-1 rounded-full bg-azul-profundo font-label text-label-sm text-turquesa">
                <span className="respira-vivo w-2.5 h-2.5 rounded-full bg-turquesa inline-block" aria-hidden="true" />
                En vivo
              </span>
            </div>
            <div className="flex items-center gap-6">
              <div className="flex items-baseline gap-4">
                <span className="font-display text-headline-md text-on-azul-oscuro tabular-nums">{hora(ctx?.ahora)}</span>
                {ctx && (
                  <span className="hidden sm:inline font-mono text-mono-md text-turquesa tabular-nums">
                    {ctx.ocupacion.ocupadas}/{ctx.ocupacion.denominador} · {ctx.ocupacion.porcentaje_entero} %
                  </span>
                )}
              </div>
              {sesion && (
                <div className="flex items-center gap-2.5 pl-4 border-l border-azul-medio">
                  <span className="w-8 h-8 rounded-full bg-turquesa text-on-turquesa font-label text-label-sm font-bold inline-flex items-center justify-center">{iniciales(sesion.nombre)}</span>
                  <div className="hidden xl:flex flex-col leading-tight">
                    <span className="font-label text-label-sm text-on-azul-oscuro">{sesion.nombre}</span>
                    <span className="font-body text-label-sm text-gris">{sesion.cargo}</span>
                  </div>
                </div>
              )}
            </div>
          </header>
          <nav aria-label="Módulos" className="lg:hidden flex gap-2 overflow-x-auto px-4 py-3 border-b border-border bg-surface-soft">
            {NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className={`focus-ring shrink-0 px-3.5 py-1.5 rounded-full font-label text-label-sm ${
                  item.href === actual.href ? "bg-turquesa text-on-turquesa" : "bg-surface border border-border text-text-secondary"
                }`}
              >
                {item.nombre}
              </Link>
            ))}
          </nav>
          <div id="contenido" className="flex-1 overflow-y-auto">{children}</div>
        </div>
      </div>
    </div>
  );
}
