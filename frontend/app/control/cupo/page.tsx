"use client";

import { useState } from "react";
import { Icono } from "../../../components/Icono";
import { Aviso, Eyebrow, Tarjeta } from "../../../components/ui";
import { ErrorApi, pedir } from "../../../lib/api";
import { legible } from "../../../lib/formato";

const TIPOS = ["general", "uci", "observacion", "pediatrica", "aislamiento"];

type Respuesta = {
  puede_recibir: boolean;
  texto: string;
  camas_disponibles_tipo: number;
  ocupacion: { porcentaje_entero: number; ocupadas: number; denominador: number };
};

export default function Cupo() {
  const [tipo, setTipo] = useState<string | null>(null);
  const [respuesta, setRespuesta] = useState<Respuesta | null>(null);
  const [error, setError] = useState("");

  async function consultar(siguiente: string) {
    setTipo(siguiente);
    setError("");
    try {
      setRespuesta(await pedir<Respuesta>(`/api/torre/cupo?tipo_cama=${siguiente}`));
    } catch (exc) {
      setRespuesta(null);
      setError(exc instanceof ErrorApi ? exc.message : "No se pudo consultar el cupo.");
    }
  }

  const titulo = respuesta ? (respuesta.puede_recibir ? "Hay cupo" : "Sin margen") : "¿Cabe esta urgencia?";

  return (
    <main className="p-6 flex justify-center">
      <Tarjeta etiqueta="Cupo de urgencia" className="w-full max-w-3xl gap-6 p-8">
        <div className="flex flex-col gap-2">
          <Eyebrow>Cupo de urgencia · CRUE</Eyebrow>
          <h2 className="font-display text-display-lg-mobile md:text-headline-lg text-azul-oscuro">{titulo}</h2>
          <p className="font-body text-body-lg text-text-secondary">Elija el tipo de cama. La respuesta usa la ocupación de este momento.</p>
        </div>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Tipo de cama">
          {TIPOS.map((item) => (
            <button
              key={item}
              type="button"
              aria-pressed={item === tipo}
              onClick={() => consultar(item)}
              className={`focus-ring px-4 py-2 rounded-full font-label text-label-lg border transition-colors duration-hover-focus ${
                item === tipo ? "bg-turquesa text-on-turquesa border-turquesa" : "bg-surface-soft text-azul-oscuro border-border hover:border-turquesa"
              }`}
            >
              {legible(item)}
            </button>
          ))}
        </div>
        {respuesta && (
          <div className={`entra-cascada rounded-lg border p-5 flex items-start gap-4 ${respuesta.puede_recibir ? "bg-turquesa-tinte border-turquesa" : "bg-ambar-tinte border-ambar"}`}>
            <span className={`w-11 h-11 rounded-full inline-flex items-center justify-center shrink-0 ${respuesta.puede_recibir ? "bg-turquesa text-surface" : "bg-ambar text-on-ambar"}`}>
              <Icono nombre={respuesta.puede_recibir ? "check" : "alerta"} className="w-6 h-6" grosor={2} />
            </span>
            <div className="flex flex-col gap-2">
              <p className="font-body text-body-lg text-text-primary">{respuesta.texto}</p>
              <p className="font-mono text-mono-md text-text-secondary tabular-nums">
                {respuesta.camas_disponibles_tipo} libres de este tipo · ocupación {respuesta.ocupacion.ocupadas}/{respuesta.ocupacion.denominador} ({respuesta.ocupacion.porcentaje_entero} %)
              </p>
            </div>
          </div>
        )}
        {error && <Aviso tono="error">{error}</Aviso>}
      </Tarjeta>
    </main>
  );
}
