"use client";

import { useState } from "react";
import { pedir } from "../../../lib/api";

const TIPOS = ["general", "uci", "observacion", "pediatrica", "aislamiento"];

type Respuesta = { puede_recibir: boolean; texto: string; camas_disponibles_tipo: number; ocupacion: { porcentaje_entero: number; ocupadas: number; denominador: number } };

export default function Cupo() {
  const [tipo, setTipo] = useState("general");
  const [respuesta, setRespuesta] = useState<Respuesta | null>(null);

  async function consultar(siguiente = tipo) {
    setTipo(siguiente);
    setRespuesta(await pedir<Respuesta>(`/api/torre/cupo?tipo_cama=${siguiente}`));
  }

  return (
    <main className="hoja cupo">
      <p className="kicker">Cupo de urgencia</p>
      <h1>{respuesta ? (respuesta.puede_recibir ? "Hay cupo" : "Sin margen") : "¿Cabe esta urgencia?"}</h1>
      <div className="tipos">
        {TIPOS.map((item) => (
          <button key={item} className={item === tipo ? "sel" : ""} onClick={() => consultar(item)}>{item}</button>
        ))}
      </div>
      <p className="respuesta">{respuesta?.texto || "Elija el tipo de cama. La respuesta usa la ocupación de ahora."}</p>
      {respuesta && <p>{respuesta.camas_disponibles_tipo} libres de este tipo · {respuesta.ocupacion.ocupadas}/{respuesta.ocupacion.denominador}</p>}
    </main>
  );
}
