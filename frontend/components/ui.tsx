import type { ReactNode } from "react";

// Piezas pequeñas del sistema de diseño que se repiten en todas las pantallas.

export function Eyebrow({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <span className={`font-eyebrow text-eyebrow uppercase text-on-turquesa-tinte ${className}`}>{children}</span>;
}

export function Tarjeta({ children, className = "", etiqueta }: { children: ReactNode; className?: string; etiqueta?: string }) {
  return (
    <section aria-label={etiqueta} className={`entra-cascada bg-surface border border-border rounded-lg p-6 mh-sombra flex flex-col gap-4 ${className}`}>
      {children}
    </section>
  );
}

export function Cabecera({ eyebrow, titulo, children }: { eyebrow: string; titulo: ReactNode; children?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div className="flex flex-col gap-1">
        <Eyebrow>{eyebrow}</Eyebrow>
        <h2 className="font-headline text-headline-md text-azul-oscuro">{titulo}</h2>
      </div>
      {children}
    </div>
  );
}

type Variante = "primario" | "secundario" | "contorno" | "peligro" | "oscuro";

const VARIANTES: Record<Variante, string> = {
  primario: "bg-turquesa text-on-turquesa hover:bg-turquesa-hover",
  secundario: "bg-surface-soft text-azul-oscuro border border-border hover:border-turquesa",
  contorno: "bg-surface text-azul-oscuro border border-azul-oscuro hover:bg-surface-soft",
  peligro: "bg-coral-tinte text-on-coral-tinte border border-coral hover:bg-coral hover:text-on-azul-oscuro",
  oscuro: "bg-azul-oscuro text-on-azul-oscuro hover:bg-azul-profundo",
};

export function Boton({
  children,
  variante = "primario",
  className = "",
  ...resto
}: { children: ReactNode; variante?: Variante } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      {...resto}
      className={`focus-ring inline-flex items-center justify-center gap-2 px-4 py-2 rounded-full font-label text-label-sm transition-colors duration-hover-focus ease-hover-focus disabled:opacity-50 disabled:cursor-not-allowed ${VARIANTES[variante]} ${className}`}
    >
      {children}
    </button>
  );
}

export const CAMPO =
  "focus-ring rounded-md border border-border bg-surface-soft px-3 py-2 text-body-md text-azul-oscuro placeholder:text-text-muted";

export function Aviso({ tono, children, className = "" }: { tono: "ok" | "error" | "ambar"; children: ReactNode; className?: string }) {
  const clases = {
    ok: "bg-turquesa-tinte text-on-turquesa-tinte border-turquesa",
    error: "bg-coral-tinte text-on-coral-tinte border-coral balanceo-rechazo",
    ambar: "bg-ambar-tinte text-on-ambar-tinte border-ambar",
  }[tono];
  return (
    <div role={tono === "error" ? "alert" : "status"} className={`rounded-md border px-4 py-3 font-body text-label-lg ${clases} ${className}`}>
      {children}
    </div>
  );
}

export function Vacio({ children }: { children: ReactNode }) {
  return <p className="font-body text-body-md text-text-secondary bg-surface-soft border border-dashed border-border rounded-md px-4 py-6 text-center">{children}</p>;
}
