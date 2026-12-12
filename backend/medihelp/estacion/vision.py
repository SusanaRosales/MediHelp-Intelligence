"""Visión local de la estación.

La imagen no sale del dispositivo. Hacia el motor solo viaja un número de gesto
o una identidad propuesta. Si OpenCV y MediaPipe no están, el camino táctil sigue.
"""

from __future__ import annotations


def proponer_numero(conteo_dedos: int | None, total_acciones: int) -> int | None:
    if conteo_dedos is None:
        return None
    if 1 <= conteo_dedos <= total_acciones:
        return conteo_dedos
    return None


def leer_dedos_desde_camara() -> int | None:
    try:
        import cv2
        import mediapipe as mp
    except ImportError as exc:
        raise RuntimeError("La visión local no está instalada en este equipo.") from exc
    manos = mp.solutions.hands.Hands(max_num_hands=1, min_detection_confidence=0.6)
    captura = cv2.VideoCapture(0)
    try:
        ok, frame = captura.read()
        if not ok:
            return None
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        resultado = manos.process(rgb)
        if not resultado.multi_hand_landmarks:
            return None
        puntos = resultado.multi_hand_landmarks[0].landmark
        puntas = (8, 12, 16, 20)
        bases = (6, 10, 14, 18)
        dedos = 0
        for punta, base in zip(puntas, bases):
            if puntos[punta].y < puntos[base].y:
                dedos += 1
        if puntos[4].x < puntos[3].x:
            dedos += 1
        return dedos or None
    finally:
        captura.release()
        manos.close()
