"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Icono, NombreIcono } from "../components/Icono";
import { CintaSimulacion, useContexto } from "../components/Shell";
import { pedir } from "../lib/api";
import { cargarPuestos, Puesto } from "../lib/puestos";

type Resumen = {
  ocupacion: { ocupadas: number; denominador: number; porcentaje_entero: number };
  quirofanos: Record<string, number>;
  alertas: unknown[];
  recomendaciones_pendientes: number;
};

const MODULOS: { titulo: string; texto: string; href: string; icono: NombreIcono }[] = [
  { titulo: "Torre de control", texto: "Plano en vivo de camas y quirófanos, alertas del turno y aprobaciones.", href: "/control", icono: "torre" },
  { titulo: "Recorrido del paciente", texto: "Los hitos desde la portería hasta la salida, con duración por tramo.", href: "/control/recorridos", icono: "reloj" },
  { titulo: "Estación", texto: "Punto de atención con credencial, rostro local y selección por gesto.", href: "/login", icono: "estacion" },
  { titulo: "Inteligencia", texto: "Una recomendación a la vez, escenarios ¿qué pasa si? y modelos.", href: "/inteligencia", icono: "grafica" },
  { titulo: "Institución", texto: "Personal, responsabilidades, meta de ocupación y conectores.", href: "/control/institucion", icono: "institucion" },
  { titulo: "Laboratorio de pruebas", texto: "Jornadas y recorridos sintéticos con la consola de eventos en vivo.", href: "/laboratorio", icono: "laboratorio" },
];

const PASOS = [
  { titulo: "Se captura el hecho", texto: "RFID, estación o sistema de origen registran el paso exacto por portería, preparación, quirófano o piso." },
  { titulo: "El gemelo cambia y el hito queda medido", texto: "La cama o el quirófano actualiza su estado y el recorrido calcula la duración real del tramo." },
  { titulo: "Una persona decide", texto: "La plataforma propone y avisa demoras; quien tiene permiso aprueba o rechaza." },
];

const BENEFICIOS: { texto: string; icono: NombreIcono }[] = [
  { texto: "Gemelos digitales", icono: "gemelos" },
  { texto: "Captura RFID", icono: "antena" },
  { texto: "Decisión humana", icono: "usuario" },
  { texto: "Datos sintéticos", icono: "escudo" },
];

function ir(id: string) {
  const reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.getElementById(id)?.scrollIntoView({ behavior: reducir ? "auto" : "smooth" });
}

export function Landing() {
  const router = useRouter();
  const ctx = useContexto(30000);
  const [resumen, setResumen] = useState<Resumen | null>(null);
  const [puestos, setPuestos] = useState<Puesto[]>([]);
  const [puesto, setPuesto] = useState("torre-muro");

  useEffect(() => {
    pedir<Resumen>("/api/torre/resumen").then(setResumen).catch(() => setResumen(null));
    cargarPuestos().then(setPuestos);
  }, []);

  const quirofanos = resumen ? Object.values(resumen.quirofanos || {}).reduce((a, b) => a + b, 0) : null;
  const cifras: { valor: string; etiqueta: string; icono: NombreIcono }[] = [
    { valor: resumen ? `${resumen.ocupacion.ocupadas}/${resumen.ocupacion.denominador}` : "—", etiqueta: "camas ocupadas", icono: "cama" },
    { valor: resumen ? `${resumen.ocupacion.porcentaje_entero} %` : "—", etiqueta: "de ocupación", icono: "ocupacion" },
    { valor: quirofanos !== null ? String(quirofanos) : "—", etiqueta: "quirófanos", icono: "quirofano" },
    { valor: resumen ? String(resumen.alertas.length) : "—", etiqueta: "alertas del turno", icono: "campana" },
    { valor: resumen ? String(resumen.recomendaciones_pendientes) : "—", etiqueta: "decisiones en espera", icono: "pulso" },
  ];

  function continuar() {
    const destino = puestos.find((p) => p.codigo === puesto)?.destino;
    router.push(destino || "/login");
  }

  return (
    <div className="min-h-screen flex flex-col">
      <div className="sticky top-0 z-50"><CintaSimulacion ctx={ctx} /></div>

      <section className="relative bg-azul-oscuro text-on-azul-oscuro overflow-hidden pb-28">
        <div className="absolute inset-0 bg-gradient-to-br from-azul-profundo via-azul-oscuro to-azul-oscuro pointer-events-none" aria-hidden="true" />
        <div className="luz-flotante absolute -top-24 -left-24 w-96 h-96 rounded-full bg-turquesa opacity-15 blur-3xl" aria-hidden="true" />
        <div className="luz-flotante-lenta absolute top-16 right-10 w-[420px] h-[420px] rounded-full bg-azul-medio opacity-20 blur-3xl" aria-hidden="true" />

        <header className="relative z-10 max-w-7xl mx-auto px-page-margin pt-6 pb-8 flex items-center justify-between gap-6">
          <a href="#inicio" onClick={(e) => { e.preventDefault(); ir("inicio"); }} className="focus-ring flex items-center gap-3 rounded-full pr-2">
            <span className="w-10 h-10 rounded-full bg-turquesa text-on-turquesa font-display font-extrabold text-title-md inline-flex items-center justify-center shadow-sm">M</span>
            <span className="font-headline text-title-md text-on-azul-oscuro leading-tight">Medihelp Capacity Intelligence</span>
          </a>
          <nav aria-label="Navegación principal" className="hidden md:flex items-center gap-8">
            <Link href="/control" className="focus-ring font-label text-label-lg hover:text-turquesa transition-colors duration-hover-focus">Torre</Link>
            <Link href="/control/recorridos" className="focus-ring font-label text-label-lg hover:text-turquesa transition-colors duration-hover-focus">Recorrido</Link>
            <Link href="/inteligencia" className="focus-ring font-label text-label-lg hover:text-turquesa transition-colors duration-hover-focus">Inteligencia</Link>
            <Link href="/laboratorio" className="focus-ring font-label text-label-lg hover:text-turquesa transition-colors duration-hover-focus">Laboratorio</Link>
          </nav>
          <Link href="/login" className="focus-ring inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-full bg-turquesa hover:bg-turquesa-hover text-on-turquesa font-label text-label-lg shadow-sm transition-colors duration-hover-focus">
            Acceder al sistema
          </Link>
        </header>

        <div id="inicio" className="relative z-10 max-w-7xl mx-auto px-page-margin pt-4 pb-12 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-6 flex flex-col gap-6">
            <span className="entra-cascada inline-flex items-center gap-2 self-start px-3.5 py-1.5 rounded-full bg-azul-profundo border border-azul-medio font-eyebrow text-eyebrow uppercase text-turquesa">
              Fase 1 · tiempos del paciente
            </span>
            <h1 className="entra-cascada font-display text-display-lg-mobile md:text-display-lg text-balance">
              <span className="block text-on-azul-oscuro">Cada minuto del paciente,</span>
              <span className="block bg-gradient-to-r from-turquesa to-azul-tinte bg-clip-text text-transparent">medido y visible.</span>
            </h1>
            <p className="entra-cascada font-body text-body-lg text-gris max-w-xl text-pretty">
              Desde la portería hasta la salida de la clínica: hitos automáticos, tramos con duración y alertas cuando una cirugía no empieza a tiempo.
            </p>
            <div className="entra-cascada flex flex-wrap items-center gap-x-5 gap-y-2.5 pt-1 text-label-sm font-label">
              {BENEFICIOS.map((b) => (
                <span key={b.texto} className="inline-flex items-center gap-1.5">
                  <Icono nombre={b.icono} className="w-4 h-4 text-turquesa" />
                  <span>{b.texto}</span>
                </span>
              ))}
            </div>
            <div className="entra-cascada flex flex-wrap items-center gap-5 pt-2">
              <Link href="/login" className="focus-ring inline-flex items-center justify-center gap-2.5 px-7 py-3.5 rounded-full bg-turquesa hover:bg-turquesa-hover text-on-turquesa font-label text-label-lg shadow-sm transition-colors duration-hover-focus">
                Acceder al sistema <Icono nombre="flecha" className="w-4 h-4" />
              </Link>
              <button type="button" onClick={() => ir("como-funciona")} className="focus-ring inline-flex items-center justify-center gap-2 px-4 py-3 rounded-full hover:text-turquesa transition-colors duration-hover-focus font-label text-label-lg">
                Ver el recorrido →
              </button>
            </div>
          </div>

          <div className="lg:col-span-6 relative flex flex-col items-center">
            <div className="entra-cascada relative w-full rounded-lg overflow-hidden mh-sombra-flotante border border-azul-medio bg-azul-profundo">
              <PlanoIsometrico />
            </div>
            <div className="entra-cascada w-full max-w-lg -mt-14 relative z-20 bg-white/70 backdrop-blur-md border border-white/60 rounded-lg p-5 mh-sombra-flotante text-text-primary">
              <div className="flex items-center justify-between gap-2 mb-3">
                <span className="font-title text-title-md text-azul-oscuro">Elija su puesto</span>
                <span className="font-mono text-mono-md text-on-turquesa-tinte bg-turquesa-tinte px-2.5 py-0.5 rounded-full">Paso 1 de 3</span>
              </div>
              <div className="grid grid-cols-3 gap-2 mb-3.5 text-center">
                <div className="px-2 py-1.5 rounded-md bg-turquesa text-on-turquesa font-label text-label-sm">1. Puesto</div>
                <div className="px-2 py-1.5 rounded-md bg-surface text-text-secondary border border-border font-label text-label-sm">2. Identificación</div>
                <div className="px-2 py-1.5 rounded-md bg-surface text-text-secondary border border-border font-label text-label-sm">3. Acciones</div>
              </div>
              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5">
                <label htmlFor="hero-puesto" className="sr-only">Puesto</label>
                <select id="hero-puesto" value={puesto} onChange={(e) => setPuesto(e.target.value)} className="focus-ring flex-1 min-w-0 rounded-md border border-border bg-surface text-text-primary font-body text-body-md px-3.5 py-2.5">
                  {puestos.length === 0 && <option value="torre-muro">Torre del turno (torre-muro)</option>}
                  {puestos.map((p) => <option key={p.codigo} value={p.codigo}>{p.titulo} ({p.codigo})</option>)}
                </select>
                <button type="button" onClick={continuar} className="focus-ring inline-flex items-center justify-center gap-1.5 px-5 py-2.5 rounded-full bg-azul-oscuro hover:bg-azul-profundo text-on-azul-oscuro font-label text-label-lg shrink-0 transition-colors duration-hover-focus">
                  Continuar →
                </button>
              </div>
            </div>
          </div>
        </div>

        <div className="absolute bottom-0 left-0 right-0 leading-none pointer-events-none" aria-hidden="true">
          <svg viewBox="0 0 1440 96" fill="none" className="w-full h-16 md:h-24" preserveAspectRatio="none">
            <path d="M0 96H1440V24C1160 88 280 88 0 24V96Z" fill="#FFFFFF" />
          </svg>
        </div>
      </section>

      <section aria-label="Cifras operativas del turno" className="relative z-30 max-w-7xl mx-auto w-full px-page-margin -mt-16">
        <div className="entra-cascada bg-surface border border-border rounded-lg p-6 md:p-7 mh-sombra-flotante grid grid-cols-2 md:grid-cols-5 gap-6 items-center">
          {cifras.map((cifra, indice) => (
            <div key={cifra.etiqueta} className={`flex items-start gap-3 ${indice === 4 ? "col-span-2 md:col-span-1" : ""}`}>
              <span className="w-10 h-10 rounded-full bg-turquesa-tinte text-on-turquesa-tinte inline-flex items-center justify-center shrink-0">
                <Icono nombre={cifra.icono} />
              </span>
              <div className="flex flex-col">
                <span className="font-display text-headline-md text-azul-oscuro tabular-nums">{cifra.valor}</span>
                <span className="font-body text-label-sm text-text-secondary">{cifra.etiqueta}</span>
              </div>
            </div>
          ))}
        </div>
        <p className="mt-3 text-center font-body text-label-sm text-text-secondary">Cifras en vivo del motor de la demostración, con datos sintéticos.</p>
      </section>

      <section id="modulos" className="max-w-7xl mx-auto w-full px-page-margin pt-section">
        <div className="flex flex-col gap-3 max-w-2xl mb-10">
          <span className="font-eyebrow text-eyebrow uppercase text-on-turquesa-tinte">Módulos</span>
          <h2 className="font-headline text-headline-lg-mobile md:text-headline-lg text-azul-oscuro">Todo el hospital en una sola vista</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-stretch">
          {MODULOS.map((modulo) => (
            <Link key={modulo.titulo} href={modulo.href} className="mh-tarjeta-rol focus-ring bg-surface border border-border rounded-lg p-6 flex flex-col justify-between gap-6 h-full">
              <div className="flex items-start justify-between gap-4">
                <span className="mh-icono-rol w-12 h-12 rounded-full bg-turquesa-tinte text-on-turquesa-tinte inline-flex items-center justify-center shrink-0">
                  <Icono nombre={modulo.icono} className="w-6 h-6" />
                </span>
                <span className="w-9 h-9 rounded-full bg-surface-soft text-azul-oscuro inline-flex items-center justify-center shrink-0">
                  <Icono nombre="flecha" className="w-4 h-4" />
                </span>
              </div>
              <div className="flex flex-col gap-1.5">
                <h3 className="font-title text-title-md text-azul-oscuro">{modulo.titulo}</h3>
                <p className="font-body text-body-md text-text-secondary">{modulo.texto}</p>
              </div>
            </Link>
          ))}
        </div>
      </section>

      <section id="como-funciona" className="bg-surface-soft border-y border-border mt-section py-section">
        <div className="max-w-7xl mx-auto px-page-margin">
          <div className="flex flex-col gap-3 max-w-2xl mb-14">
            <span className="font-eyebrow text-eyebrow uppercase text-on-turquesa-tinte">Cómo funciona</span>
            <h2 className="font-headline text-headline-lg-mobile md:text-headline-lg text-azul-oscuro">Del hecho en piso a una decisión aprobada</h2>
          </div>
          <div className="relative grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="hidden md:block absolute top-6 left-12 right-12 h-0.5 bg-border z-0" aria-hidden="true">
              <div className="linea-scroll h-full w-full bg-turquesa" />
            </div>
            {PASOS.map((paso, indice) => (
              <div key={paso.titulo} className="entra-cascada relative z-10 flex flex-col gap-4" style={{ animationDelay: `${indice * 80}ms` }}>
                <div className={`w-12 h-12 rounded-full font-display font-bold text-title-md inline-flex items-center justify-center ring-4 ring-surface-soft tabular-nums ${indice === 1 ? "bg-turquesa text-on-turquesa" : "bg-azul-oscuro text-on-azul-oscuro"}`}>
                  {indice + 1}
                </div>
                <div className="bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-2">
                  <h3 className="font-title text-title-md text-azul-oscuro">{paso.titulo}</h3>
                  <p className="font-body text-body-md text-text-secondary">{paso.texto}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <footer className="mt-auto bg-azul-oscuro text-on-azul-oscuro border-t border-azul-profundo">
        <div className="max-w-7xl mx-auto px-page-margin py-12 grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
          <div className="md:col-span-5 flex flex-col gap-3">
            <div className="flex items-center gap-3">
              <span className="w-9 h-9 rounded-full bg-turquesa text-on-turquesa font-display font-extrabold text-body-lg inline-flex items-center justify-center">M</span>
              <span className="font-headline text-title-md">Medihelp Capacity Intelligence</span>
            </div>
            <p className="font-body text-body-md text-gris">Gestión de capacidad hospitalaria con gemelos digitales. La decisión operativa permanece en una persona autorizada.</p>
            <span className="font-label text-label-sm text-turquesa">Datos sintéticos de demostración</span>
          </div>
          <div className="md:col-span-4 flex flex-col gap-2">
            <span className="font-eyebrow text-eyebrow uppercase text-turquesa">Enlaces</span>
            <div className="grid grid-cols-2 gap-x-6 gap-y-2 pt-1 font-body text-label-lg text-gris">
              <Link href="/control" className="focus-ring hover:text-turquesa">Torre</Link>
              <Link href="/control/recorridos" className="focus-ring hover:text-turquesa">Recorrido</Link>
              <Link href="/inteligencia" className="focus-ring hover:text-turquesa">Inteligencia</Link>
              <Link href="/laboratorio" className="focus-ring hover:text-turquesa">Laboratorio</Link>
              <Link href="/privacidad" className="focus-ring hover:text-turquesa">Privacidad</Link>
            </div>
          </div>
          <div className="md:col-span-3 flex flex-col gap-2">
            <span className="font-eyebrow text-eyebrow uppercase text-turquesa">Acceso rápido</span>
            <Link href="/login" className="focus-ring self-start px-5 py-2.5 rounded-full bg-turquesa hover:bg-turquesa-hover text-on-turquesa font-label text-label-lg transition-colors duration-hover-focus">
              Acceder al sistema
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

// Ilustración propia: un piso en perspectiva isométrica con camas y la línea luminosa de los hitos.
function PlanoIsometrico() {
  const punto = (x: number, y: number): [number, number] => [240 + (x - y) * 26, 70 + (x + y) * 13];
  const iso = (x: number, y: number) => punto(x, y).join(",");
  const colores = ["#12C2B5", "#2F6FDB", "#12C2B5", "#F2A93B", "#2F6FDB", "#12C2B5", "#2F6FDB", "#E6F8F6"];
  const camas: { x: number; y: number; c: string }[] = [];
  for (let fila = 0; fila < 2; fila += 1) {
    for (let col = 0; col < 6; col += 1) camas.push({ x: col + 0.3, y: fila * 4 + 0.3, c: colores[(col + fila * 3) % colores.length] });
  }
  const ruta = [[0.8, 2.4], [2.2, 2.6], [3.6, 2.2], [4.9, 2.8], [6.2, 2.3], [6.8, 1.2]];
  return (
    <svg viewBox="0 0 480 300" className="respira w-full h-[350px]" role="img" aria-label="Ilustración de un piso de hospital con camas y la línea de hitos del paciente">
      <defs>
        <linearGradient id="rutaLuz" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#12C2B5" stopOpacity="0.2" />
          <stop offset="50%" stopColor="#12C2B5" stopOpacity="0.95" />
          <stop offset="100%" stopColor="#EAF1FD" stopOpacity="0.9" />
        </linearGradient>
        <linearGradient id="piso" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#0A2A5E" />
          <stop offset="100%" stopColor="#061A3D" />
        </linearGradient>
      </defs>
      <polygon points={`${iso(-0.5, -0.5)} ${iso(7.5, -0.5)} ${iso(7.5, 8.5)} ${iso(-0.5, 8.5)}`} fill="url(#piso)" stroke="#2F6FDB" strokeOpacity="0.5" />
      {Array.from({ length: 9 }).map((_, i) => {
        const [x1, y1] = punto(i - 0.5, -0.5);
        const [x2, y2] = punto(i - 0.5, 8.5);
        return <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#2F6FDB" strokeOpacity="0.12" />;
      })}
      {camas.map((cama, i) => (
        <polygon
          key={i}
          points={`${iso(cama.x, cama.y)} ${iso(cama.x + 0.7, cama.y)} ${iso(cama.x + 0.7, cama.y + 1.3)} ${iso(cama.x, cama.y + 1.3)}`}
          fill={cama.c}
          fillOpacity={cama.c === "#E6F8F6" ? 0.5 : 0.85}
          stroke="#FFFFFF"
          strokeOpacity="0.4"
        />
      ))}
      <polyline points={ruta.map(([x, y]) => iso(x, y)).join(" ")} fill="none" stroke="url(#rutaLuz)" strokeWidth="2.5" strokeLinecap="round" strokeDasharray="6 4" />
      {ruta.map(([x, y], i) => {
        const [cx, cy] = punto(x, y);
        const ultimo = i === ruta.length - 1;
        return <circle key={i} cx={cx} cy={cy} r={ultimo ? 6 : 5} fill={ultimo ? "#EAF1FD" : "#12C2B5"} stroke={ultimo ? "#12C2B5" : "none"} strokeWidth="2" />;
      })}
    </svg>
  );
}
