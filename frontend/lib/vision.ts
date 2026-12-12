export type Punto = { x: number; y: number };

export type MarcoVision = {
  dedos: number | null;
  rostro: number[] | null;
};

const WASM = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.17/wasm";
const MODELO_MANO =
  "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";
const MODELO_ROSTRO =
  "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task";

type PuntoMp = { x: number; y: number };

export function contarDedos(puntos: PuntoMp[], mano: string) {
  let total = 0;
  const dedos: [number, number][] = [
    [8, 6],
    [12, 10],
    [16, 14],
    [20, 18],
  ];
  for (const [punta, base] of dedos) {
    if (puntos[punta].y < puntos[base].y) total += 1;
  }
  const pulgarExtendido = mano === "Left" ? puntos[4].x > puntos[3].x : puntos[4].x < puntos[3].x;
  if (pulgarExtendido) total += 1;
  return total;
}

const INDICES_ROSTRO = [1, 4, 6, 10, 13, 14, 33, 133, 263, 362, 61, 291, 199];

export function vectorRostro(puntos: PuntoMp[]) {
  const utiles = INDICES_ROSTRO.map((indice) => puntos[indice]).filter(Boolean);
  if (utiles.length < 8 || !puntos[33] || !puntos[263]) return null;
  const centroX = utiles.reduce((suma, punto) => suma + punto.x, 0) / utiles.length;
  const centroY = utiles.reduce((suma, punto) => suma + punto.y, 0) / utiles.length;
  const escala = Math.hypot(puntos[33].x - puntos[263].x, puntos[33].y - puntos[263].y) || 1;
  const vector: number[] = [];
  for (const indice of INDICES_ROSTRO) {
    const punto = puntos[indice];
    if (!punto) continue;
    vector.push((punto.x - centroX) / escala, (punto.y - centroY) / escala);
  }
  return vector;
}

function dibujar(canvas: HTMLCanvasElement, video: HTMLVideoElement, puntos: PuntoMp[] | null) {
  const contexto = canvas.getContext("2d");
  if (!contexto) return;
  const ancho = video.videoWidth || 640;
  const alto = video.videoHeight || 480;
  if (canvas.width !== ancho) canvas.width = ancho;
  if (canvas.height !== alto) canvas.height = alto;
  contexto.clearRect(0, 0, ancho, alto);
  if (!puntos) return;
  contexto.strokeStyle = "#12C2B5";
  contexto.fillStyle = "#12C2B5";
  contexto.lineWidth = 3;
  contexto.beginPath();
  for (const punto of puntos) {
    contexto.moveTo(punto.x * ancho, punto.y * alto);
    contexto.arc(punto.x * ancho, punto.y * alto, 4, 0, Math.PI * 2);
  }
  contexto.fill();
}

export async function iniciarVision(
  video: HTMLVideoElement,
  canvas: HTMLCanvasElement,
  alCambio: (marco: MarcoVision) => void,
) {
  const flujo = await navigator.mediaDevices.getUserMedia({
    video: { facingMode: "user", width: { ideal: 960 }, height: { ideal: 720 } },
    audio: false,
  });
  video.srcObject = flujo;
  await video.play();

  const cargar = new Function("url", "return import(url)") as (url: string) => Promise<any>;
  const mediapipe = await cargar("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.17/+esm");
  const archivos = await mediapipe.FilesetResolver.forVisionTasks(WASM);
  const crear = async (clase: any, modelo: string, extra: Record<string, unknown>) => {
    try {
      return await clase.createFromOptions(archivos, {
        baseOptions: { modelAssetPath: modelo, delegate: "GPU" },
        ...extra,
      });
    } catch {
      return clase.createFromOptions(archivos, {
        baseOptions: { modelAssetPath: modelo, delegate: "CPU" },
        ...extra,
      });
    }
  };
  const manos = await crear(mediapipe.HandLandmarker, MODELO_MANO, { runningMode: "VIDEO", numHands: 1 });
  const rostros = await crear(mediapipe.FaceLandmarker, MODELO_ROSTRO, { runningMode: "VIDEO", numFaces: 1 });

  let activo = true;
  let anterior = 0;
  const cuadro = () => {
    if (!activo) return;
    const ahora = performance.now();
    if (video.readyState >= 2 && ahora - anterior > 80) {
      anterior = ahora;
      const mano = manos.detectForVideo(video, ahora);
      const rostro = rostros.detectForVideo(video, ahora);
      const puntos = mano.landmarks?.[0] as PuntoMp[] | undefined;
      const lado = mano.handednesses?.[0]?.[0]?.categoryName || "Right";
      dibujar(canvas, video, puntos || null);
      alCambio({
        dedos: puntos ? contarDedos(puntos, lado) : null,
        rostro: rostro.faceLandmarks?.[0] ? vectorRostro(rostro.faceLandmarks[0] as PuntoMp[]) : null,
      });
    }
    requestAnimationFrame(cuadro);
  };
  requestAnimationFrame(cuadro);

  return () => {
    activo = false;
    flujo.getTracks().forEach((pista) => pista.stop());
    manos.close();
    rostros.close();
  };
}
