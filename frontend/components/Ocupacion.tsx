import { posicion } from "../lib/formato";

// Escala horizontal 60–100 % con la banda de confort, el centro (meta) y el aviso.
export function EscalaOcupacion({
  valor,
  meta,
  baja,
  alta,
  aviso,
  alto = "h-4",
}: {
  valor: number;
  meta: number;
  baja: number;
  alta: number;
  aviso?: number;
  alto?: string;
}) {
  const izquierda = parseFloat(posicion(baja));
  const derecha = parseFloat(posicion(alta));
  return (
    <div className="flex flex-col gap-1.5">
      <div className={`relative ${alto} w-full rounded-full bg-surface-soft border border-border overflow-hidden`}>
        <div className="absolute top-0 bottom-0 bg-turquesa-tinte border-x border-turquesa" style={{ left: `${izquierda}%`, width: `${derecha - izquierda}%` }} />
        <div className="absolute top-0 bottom-0 w-0.5 bg-turquesa-hover z-10" style={{ left: posicion(meta) }} title={`Meta ${Math.round(meta * 100)} %`} />
        {aviso !== undefined && <div className="absolute top-0 bottom-0 w-0.5 bg-ambar z-10" style={{ left: posicion(aviso) }} title={`Aviso ${Math.round(aviso * 100)} %`} />}
        <div className="aguja-ocupacion absolute top-0 bottom-0 w-1.5 -ml-[3px] rounded-full bg-azul-oscuro z-20" style={{ left: posicion(valor) }} />
      </div>
      <div className="flex justify-between font-mono text-label-sm text-text-secondary tabular-nums">
        <span>60 %</span>
        <span className="text-on-turquesa-tinte font-semibold">
          {Math.round(baja * 100)}–{Math.round(alta * 100)} %
        </span>
        <span>{aviso !== undefined ? `Aviso ${Math.round(aviso * 100)} %` : "100 %"}</span>
      </div>
    </div>
  );
}
