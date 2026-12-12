from __future__ import annotations

import json
import queue
import threading
from typing import Any


class Publicador:
    def publicar(self, mensaje: dict[str, Any]) -> None:
        raise NotImplementedError

    def suscribir(self) -> "Buzon":
        raise NotImplementedError


class Buzon:
    def obtener(self, timeout: float = 12) -> dict[str, Any] | None:
        raise NotImplementedError

    def cerrar(self) -> None:
        return None


class _BuzonMemoria(Buzon):
    def __init__(self, cola: queue.Queue, dueno: "PublicadorMemoria"):
        self._cola = cola
        self._dueno = dueno
        self._cerrado = False

    def obtener(self, timeout: float = 12) -> dict[str, Any] | None:
        try:
            return self._cola.get(timeout=timeout)
        except queue.Empty:
            return None

    def cerrar(self) -> None:
        if self._cerrado:
            return
        self._cerrado = True
        self._dueno._quitar(self._cola)


class PublicadorMemoria(Publicador):
    def __init__(self) -> None:
        self._colas: list[queue.Queue] = []
        self._lock = threading.Lock()

    def publicar(self, mensaje: dict[str, Any]) -> None:
        with self._lock:
            colas = list(self._colas)
        for cola in colas:
            try:
                cola.put_nowait(mensaje)
            except queue.Full:
                continue

    def suscribir(self) -> Buzon:
        cola: queue.Queue = queue.Queue(maxsize=200)
        with self._lock:
            self._colas.append(cola)
        return _BuzonMemoria(cola, self)

    def _quitar(self, cola: queue.Queue) -> None:
        with self._lock:
            if cola in self._colas:
                self._colas.remove(cola)


class _BuzonRedis(Buzon):
    def __init__(self, pubsub: Any):
        self._pubsub = pubsub

    def obtener(self, timeout: float = 12) -> dict[str, Any] | None:
        mensaje = self._pubsub.get_message(ignore_subscribe_messages=True, timeout=timeout)
        if not mensaje or mensaje.get("type") != "message":
            return None
        data = mensaje.get("data")
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        try:
            return json.loads(data)
        except json.JSONDecodeError:
            return {"tipo": "aviso", "texto": str(data)}

    def cerrar(self) -> None:
        self._pubsub.close()


class PublicadorRedis(Publicador):
    def __init__(self, cliente: Any, canal: str = "medihelp"):
        self._cliente = cliente
        self._canal = canal

    def publicar(self, mensaje: dict[str, Any]) -> None:
        self._cliente.publish(self._canal, json.dumps(mensaje, default=str))

    def suscribir(self) -> Buzon:
        pubsub = self._cliente.pubsub(ignore_subscribe_messages=True)
        pubsub.subscribe(self._canal)
        return _BuzonRedis(pubsub)


def crear_publicador(redis_url: str | None) -> Publicador:
    if not redis_url:
        return PublicadorMemoria()
    import redis

    cliente = redis.Redis.from_url(redis_url, decode_responses=True)
    try:
        cliente.ping()
    except redis.RedisError:
        return PublicadorMemoria()
    return PublicadorRedis(cliente)
