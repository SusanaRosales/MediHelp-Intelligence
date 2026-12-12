export type Plantilla = {
  personaId: string;
  nombre: string;
  cargo: string;
  rfid: string;
  vector: number[];
};

const CLAVE = "medihelp-plantillas-rostro";

export function leerPlantillas(): Plantilla[] {
  try {
    const crudo = window.localStorage.getItem(CLAVE);
    return crudo ? (JSON.parse(crudo) as Plantilla[]) : [];
  } catch {
    return [];
  }
}

export function guardarPlantilla(plantilla: Plantilla) {
  const todas = leerPlantillas().filter((item) => item.personaId !== plantilla.personaId);
  todas.push(plantilla);
  window.localStorage.setItem(CLAVE, JSON.stringify(todas));
}

function coseno(a: number[], b: number[]) {
  const n = Math.min(a.length, b.length);
  let producto = 0;
  let normaA = 0;
  let normaB = 0;
  for (let i = 0; i < n; i += 1) {
    producto += a[i] * b[i];
    normaA += a[i] * a[i];
    normaB += b[i] * b[i];
  }
  if (!normaA || !normaB) return 0;
  return producto / Math.sqrt(normaA * normaB);
}

export function reconocer(vector: number[], umbral = 0.9): Plantilla | null {
  let mejor: Plantilla | null = null;
  let puntaje = umbral;
  for (const plantilla of leerPlantillas()) {
    const valor = coseno(vector, plantilla.vector);
    if (valor >= puntaje) {
      puntaje = valor;
      mejor = plantilla;
    }
  }
  return mejor;
}

export function promediar(vectores: number[][]) {
  if (!vectores.length) return [];
  const largo = vectores[0].length;
  const suma = new Array(largo).fill(0);
  for (const vector of vectores) {
    for (let i = 0; i < largo; i += 1) suma[i] += vector[i];
  }
  return suma.map((valor) => valor / vectores.length);
}
