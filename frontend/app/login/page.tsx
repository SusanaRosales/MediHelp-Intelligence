"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { Icono, NombreIcono } from "../../components/Icono";
import { CintaSimulacion, useContexto } from "../../components/Shell";
import { Eyebrow } from "../../components/ui";
import { cargarPuestos, destinoDeCodigo, Puesto } from "../../lib/puestos";

function iconoDe(codigo: string): NombreIcono {
  if (codigo === "torre-muro") return "torre";
  if (codigo === "inteligencia") return "grafica";
  if (codigo === "institucion") return "institucion";
  if (codigo === "laboratorio") return "laboratorio";
  return "estacion";
}

export default function Acceso() {
  const router = useRouter();
  const ctx = useContexto(60000);
  const [puestos, setPuestos] = useState<Puesto[]>([]);
  const [codigo, setCodigo] = useState("");
  const [elegido, setElegido] = useState<Puesto | null>(null);

  useEffect(() => {
    cargarPuestos().then(setPuestos);
  }, []);

  function abrir(puesto: Puesto) {
    setElegido(puesto);
    router.push(puesto.destino);
  }

  function entrar(evento: FormEvent) {
    evento.preventDefault();
    if (!codigo.trim()) return;
    router.push(destinoDeCodigo(codigo, puestos));
  }

  return (
    <div className="min-h-screen flex flex-col">
      <CintaSimulacion ctx={ctx} />
      <section aria-label="Elija el puesto" className="relative flex-1 bg-surface overflow-hidden py-12 px-page-margin">
        <div className="luz-flotante absolute -top-24 right-0 w-[460px] h-[460px] rounded-full bg-turquesa opacity-15 blur-3xl" aria-hidden="true" />
        <div className="relative z-10 max-w-4xl mx-auto flex flex-col gap-8">
          <div className="flex items-center justify-between gap-4">
            <Link href="/" className="focus-ring inline-flex items-center gap-2 px-4 py-2 rounded-full bg-surface-soft border border-border text-azul-oscuro hover:border-turquesa font-label text-label-lg transition-colors duration-hover-focus">
              <Icono nombre="izquierda" className="w-4 h-4" /> Volver a la portada
            </Link>
            <span className="font-mono text-mono-md text-on-turquesa-tinte bg-turquesa-tinte px-3 py-1 rounded-full">{ctx?.hospital || "Clínica Medihelp"}</span>
          </div>
          <div className="flex flex-col gap-2">
            <Eyebrow>Acceso por puesto</Eyebrow>
            <h1 className="font-headline text-headline-lg text-azul-oscuro">Elija el puesto</h1>
            <p className="font-body text-body-lg text-text-secondary">
              Escriba el código del puesto o elija una estación. La credencial se pide dentro de la estación o de la institución.
            </p>
          </div>

          <form onSubmit={entrar} className="entra-cascada bg-surface border border-border rounded-lg p-5 mh-sombra flex flex-col gap-2">
            <label htmlFor="codigo-puesto" className="font-label text-label-lg text-azul-oscuro">Código del puesto</label>
            <div className="flex flex-col sm:flex-row gap-3">
              <input
                id="codigo-puesto"
                list="codigos-puesto"
                value={codigo}
                onChange={(e) => setCodigo(e.target.value)}
                placeholder="Ej. torre-muro, est-admisiones, est-bloque…"
                className="focus-ring flex-1 rounded-md border border-border bg-surface-soft text-text-primary font-mono text-mono-md px-4 py-3"
              />
              <button type="submit" className="focus-ring px-6 py-3 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-lg transition-colors duration-hover-focus">
                Entrar
              </button>
            </div>
            <datalist id="codigos-puesto">
              {puestos.map((p) => <option key={p.codigo} value={p.codigo}>{p.titulo}</option>)}
            </datalist>
          </form>

          {elegido && (
            <div className="flex items-center justify-between gap-4 px-5 py-3.5 rounded-lg bg-turquesa-tinte border border-turquesa text-on-turquesa-tinte" role="status">
              <span className="inline-flex items-center gap-2.5 font-label text-label-lg"><Icono nombre="check" className="w-5 h-5" /> Abriendo {elegido.titulo}…</span>
              <span className="font-mono text-mono-md">Turno activo</span>
            </div>
          )}

          <div className="flex flex-col gap-3">
            {puestos.length === 0 && Array.from({ length: 4 }).map((_, i) => <div key={i} className="skeleton h-[76px] rounded-lg" />)}
            {puestos.map((puesto, indice) => (
              <button
                key={puesto.codigo}
                type="button"
                onClick={() => abrir(puesto)}
                style={{ animationDelay: `${indice * 40}ms` }}
                className="mh-tarjeta-rol entra-cascada focus-ring w-full bg-surface border border-border rounded-lg px-6 py-4 flex items-center justify-between gap-4 text-left"
              >
                <span className="flex items-center gap-4 min-w-0">
                  <span className="mh-icono-rol w-11 h-11 rounded-full bg-turquesa-tinte text-on-turquesa-tinte inline-flex items-center justify-center shrink-0">
                    <Icono nombre={iconoDe(puesto.codigo)} />
                  </span>
                  <span className="flex flex-col min-w-0">
                    <span className="font-title text-title-md text-azul-oscuro">{puesto.titulo}</span>
                    <span className="font-body text-label-sm text-text-secondary truncate">{puesto.detalle}</span>
                  </span>
                </span>
                <span className="font-mono text-mono-md text-on-turquesa-tinte bg-turquesa-tinte px-3 py-1 rounded-full shrink-0">{puesto.codigo}</span>
              </button>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
