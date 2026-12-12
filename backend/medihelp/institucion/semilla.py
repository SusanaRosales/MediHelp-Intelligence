from __future__ import annotations

import uuid
from datetime import timedelta

from medihelp.credenciales import huella
from medihelp.institucion.modelos import (
    Area,
    AsignacionResponsabilidad,
    Conector,
    Credencial,
    EstadoOperativo,
    EstacionDispositivo,
    Habitacion,
    Hospital,
    Persona,
    Recurso,
    Responsabilidad,
    TransicionEstado,
)
from medihelp.inteligencia.modelos import ModeloVersion
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado, Paciente
from medihelp.nucleo.motor import foto_de
from medihelp.nucleo.reglas import CATALOGO, ESTADOS_INICIALES, SERVICIO_A_AREA, TRANSICIONES_INICIALES
from medihelp.recorrido.servicio import PERSONAL_RECORRIDO, asegurar_recorrido
from medihelp.tiempo import instante

HOSPITAL_ID = "hosp-demo"

ROSTER = [
    {"persona_id": "p-leon", "nombre": "M. León", "cargo": "Gestión de cupos", "rfid": "rfid-leon"},
    {"persona_id": "p-herrera", "nombre": "J. Herrera", "cargo": "Jefatura de turno", "rfid": "rfid-herrera"},
    {"persona_id": "p-castro", "nombre": "L. Castro", "cargo": "Admisión", "rfid": "rfid-castro"},
    {"persona_id": "p-perez", "nombre": "Dra. Pérez", "cargo": "Cirugía general", "rfid": "rfid-perez"},
    {"persona_id": "p-salas", "nombre": "Dr. Salas", "cargo": "Anestesiología", "rfid": "rfid-salas"},
    {"persona_id": "p-ramirez", "nombre": "J. Ramírez", "cargo": "Enfermería", "rfid": "rfid-ramirez"},
    {"persona_id": "p-ortiz", "nombre": "N. Ortiz", "cargo": "Enfermería", "rfid": "rfid-ortiz"},
    {"persona_id": "p-diaz", "nombre": "C. Díaz", "cargo": "Limpieza", "rfid": "rfid-diaz"},
    {"persona_id": "p-mora", "nombre": "T. Mora", "cargo": "Limpieza", "rfid": "rfid-mora"},
    {"persona_id": "p-pena", "nombre": "R. Peña", "cargo": "Mantenimiento", "rfid": "rfid-pena"},
    {"persona_id": "p-ruiz", "nombre": "A. Ruiz", "cargo": "Administración de la plataforma", "rfid": "rfid-ruiz"},
    {"persona_id": "p-dev-ascendra", "nombre": "dev-Ascendra", "cargo": "Administración de personal", "rfid": "dev-Ascendra"},
    {"persona_id": "p-dev-paez", "nombre": "dev-Paez", "cargo": "Administración de personal", "rfid": "dev-Paez"},
    {"persona_id": "p-dev-rosales", "nombre": "dev-Rosales", "cargo": "Administración de personal", "rfid": "dev-Rosales"},
    {"persona_id": "p-nieto", "nombre": "Q. Nieto", "cargo": "Analista", "rfid": "rfid-nieto"},
    {"persona_id": "p-vega", "nombre": "S. Vega", "cargo": "CRUE", "rfid": "rfid-vega"},
    {"persona_id": "p-fuentes", "nombre": "L. Fuentes", "cargo": "Enfermería", "rfid": "rfid-fuentes"},
]

# id, nombre, cargo, especialidad, area, turno, identificacion, sistema, rostro
PERSONAS = [
    ("p-leon", "M. León", "Gestión de cupos", "gestión", None, "manana", "CC-1001", False, False),
    ("p-herrera", "J. Herrera", "Jefatura de turno", "dirección", None, "manana", "CC-1002", False, False),
    ("p-castro", "L. Castro", "Admisión", "admisión", "urgencias", "manana", "CC-1003", False, False),
    ("p-perez", "Dra. Pérez", "Cirugía general", "cirugía general", "bloque", "manana", "CC-1004", False, True),
    ("p-salas", "Dr. Salas", "Anestesiología", "anestesia", "bloque", "manana", "CC-1005", False, False),
    ("p-ramirez", "J. Ramírez", "Enfermería", "enfermería", "cirugia", "manana", "CC-1006", False, False),
    ("p-ortiz", "N. Ortiz", "Enfermería", "enfermería", "medicina", "manana", "CC-1007", False, False),
    ("p-fuentes", "L. Fuentes", "Enfermería", "enfermería", "uci", "manana", "CC-1008", False, False),
    ("p-diaz", "C. Díaz", "Limpieza", "aseo", "bloque", "manana", "CC-1009", False, False),
    ("p-mora", "T. Mora", "Limpieza", "aseo", "medicina", "manana", "CC-1010", False, False),
    ("p-pena", "R. Peña", "Mantenimiento", "biomédico", None, "manana", "CC-1011", False, False),
    ("p-ruiz", "A. Ruiz", "Administración de la plataforma", "sistemas", None, "manana", "CC-1012", False, False),
    ("p-dev-ascendra", "dev-Ascendra", "Administración de personal", "plataforma", None, "manana", "CC-DEV-ASC", False, False),
    ("p-dev-paez", "dev-Paez", "Administración de personal", "plataforma", None, "manana", "CC-DEV-PAE", False, False),
    ("p-dev-rosales", "dev-Rosales", "Administración de personal", "plataforma", None, "manana", "CC-DEV-ROS", False, False),
    ("p-nieto", "Q. Nieto", "Analista", "modelos", None, "manana", "CC-1013", False, False),
    ("p-vega", "S. Vega", "CRUE", "referencia", None, "manana", "CC-1014", False, False),
    ("p-as400", "Canal AS/400", "Sistema de origen", "admisión", None, "manana", "SYS-AS400", True, False),
    ("p-db2", "Canal DB2", "Sistema de origen", "censo", None, "manana", "SYS-DB2", True, False),
    ("p-ble", "Canal BLE", "Sistema de origen", "equipos", None, "manana", "SYS-BLE", True, False),
]

ASIGNACIONES: dict[str, list] = {
    "p-castro": ["registrar_paciente", "registrar_egreso", "consultar_cupo"],
    "p-leon": [
        "asignar_cama", "aprobar_recomendacion", "programar_cirugia", "abrir_contingencia",
        "liberar_reserva", "bloquear_cama", "desbloquear_cama", "priorizar_limpieza",
        "compensar", "consultar_cupo", "operar_simulacion",
    ],
    "p-herrera": ["avalar_hospitalizacion", "registrar_consideracion", "consultar_cupo"],
    "p-perez": [
        ("iniciar_cirugia", "bloque"),
        ("cerrar_cirugia", "bloque"),
        ("registrar_consideracion", "cirugia"),
        ("avalar_hospitalizacion", "cirugia"),
    ],
    "p-salas": [
        ("confirmar_anestesia", "bloque"),
        ("iniciar_anestesia", "bloque"),
        ("cerrar_anestesia", "bloque"),
    ],
    "p-ramirez": [("confirmar_atencion", "cirugia")],
    "p-ortiz": [("confirmar_atencion", "medicina"), ("validar_limpieza", "medicina")],
    "p-fuentes": [("confirmar_atencion", "uci"), ("validar_limpieza", "uci")],
    "p-diaz": [("iniciar_limpieza", "bloque"), ("cerrar_limpieza", "bloque")],
    "p-mora": [("iniciar_limpieza", "medicina"), ("cerrar_limpieza", "medicina")],
    "p-pena": ["iniciar_mantenimiento", "cerrar_mantenimiento"],
    "p-ruiz": ["operar_simulacion", "compensar"],
    "p-dev-ascendra": ["administrar_config", "operar_simulacion"],
    "p-dev-paez": ["administrar_config", "operar_simulacion"],
    "p-dev-rosales": ["administrar_config", "operar_simulacion"],
    "p-nieto": ["aprobar_modelo"],
    "p-vega": ["consultar_cupo"],
    "p-as400": ["ingreso_origen", "registrar_egreso", "indicar_alta", "programar_cirugia"],
    "p-db2": ["incorporar_censo"],
    "p-ble": ["equipo_visto"],
}

# codigo, nombre, piso, camas, tipo, inspeccion, tope, enfermeras, (ocup, disp, pend, limp), inicio, indice_disponible
PLANTA = [
    ("urgencias", "Urgencias", 1, 18, "observacion", False, 6, 4, (12, 4, 2, 0), 101, None),
    ("medicina", "Medicina interna", 2, 48, "general", False, 8, 6, (40, 2, 4, 2), 1, None),
    ("cirugia", "Cirugía", 3, 36, "general", False, 6, 6, (30, 1, 3, 2), 201, 13),
    ("uci", "UCI", 4, 16, "uci", True, 2, 8, (12, 2, 2, 0), 1, None),
    ("gineco", "Ginecología", 5, 24, "general", False, 6, 4, (18, 4, 0, 2), 1, None),
    ("pediatria", "Pediatría", 6, 20, "pediatrica", False, 5, 4, (16, 3, 1, 0), 1, None),
    ("especial", "Especiales", 7, 18, "aislamiento", True, 4, 4, (14, 2, 2, 0), 1, None),
    ("bloque", "Bloque quirúrgico", 3, 0, "general", False, 1, 4, (0, 0, 0, 0), 1, None),
]

SERVICIO_AREA = {codigo: servicio for servicio, (codigo, _tipo) in SERVICIO_A_AREA.items()}

QUIROFANOS = [
    ("QX-1", "disponible"),
    ("QX-2", "disponible"),
    ("QX-3", "disponible"),
    ("QX-4", "disponible"),
    ("QX-5", "en_limpieza"),
    ("QX-6", "disponible"),
    ("QX-7", "en_mantenimiento"),
    ("QX-8", "disponible"),
]

CONECTORES = [
    ("rfid", "activo"),
    ("ble", "activo"),
    ("db2", "activo"),
    ("as400", "activo"),
    ("hl7", "detenido"),
    ("archivo", "detenido"),
    ("orbital", "detenido"),
    ("bmi", "detenido"),
]


def _nid() -> str:
    return uuid.uuid4().hex


def _plan(ocupadas: int, disponibles: int, pendientes: int, limpieza: int, indice: int | None) -> list[str]:
    estados = (["ocupada"] * ocupadas) + (["disponible"] * disponibles) + (["pendiente_limpieza"] * pendientes) + (["en_limpieza"] * limpieza)
    if indice is None:
        return estados
    actual = estados.index("disponible")
    estados[actual], estados[indice] = estados[indice], estados[actual]
    return estados


def _genesis(db, recurso: Recurso, gemelo: GemeloEstado, cuando) -> None:
    db.add(
        Evento(
            id=_nid(),
            solicitud_id=f"genesis-{recurso.id}",
            hospital_id=recurso.hospital_id,
            tipo="alta_recurso",
            ocurrido_en=cuando,
            autor_tipo="sistema",
            autor_id="p-ruiz",
            autor_nombre="A. Ruiz",
            recurso_id=recurso.id,
            episodio_id=gemelo.episodio_id,
            estado_anterior=None,
            estado_nuevo=gemelo.estado,
            fuente="adaptador",
            resultado="aplicado",
            dispositivo_id=None,
            carga={"foto": foto_de(gemelo)},
            version_gemelo=gemelo.version,
            motivo=None,
        )
    )


def _gemelo(recurso: Recurso, estado: str, cuando, **extra) -> GemeloEstado:
    return GemeloEstado(
        recurso_id=recurso.id,
        hospital_id=recurso.hospital_id,
        estado=estado,
        version=1,
        episodio_id=extra.get("episodio_id"),
        alias_paciente=extra.get("alias_paciente"),
        responsable_id=extra.get("responsable_id"),
        ocupada_desde=extra.get("ocupada_desde"),
        disponible_estimada=None,
        actualizado_en=cuando,
        detalle=extra.get("detalle") or {},
    )


def sembrar(db) -> None:
    if db.get(Hospital, HOSPITAL_ID) is not None:
        return
    ahora = instante(6, 40)
    db.add(
        Hospital(
            id=HOSPITAL_ID,
            nombre="Hospital de demostración",
            es_simulacion=True,
            meta_ocupacion=0.85,
            banda_baja=0.82,
            banda_alta=0.88,
            aviso_saturacion=0.90,
            piso_holgura=0.75,
            minutos_limpieza_cama=40,
            minutos_limpieza_quirofano=25,
            tasa_ingresos_por_hora=1.75,
            zona_horaria="America/Bogota",
        )
    )
    db.flush()
    areas: dict[str, Area] = {}
    for codigo, nombre, piso, _n, tipo, inspeccion, tope, enfermeras, _mix, _inicio, _idx in PLANTA:
        area = Area(
            id=f"area-{codigo}",
            hospital_id=HOSPITAL_ID,
            codigo=codigo,
            nombre=nombre,
            piso=piso,
            exige_inspeccion=inspeccion,
            tope_carga_enfermeria=tope,
            enfermeras_en_turno=enfermeras,
            tipo_cama=tipo,
        )
        areas[codigo] = area
        db.add(area)
    area_cont = Area(
        id="area-contingencia",
        hospital_id=HOSPITAL_ID,
        codigo="contingencia",
        nombre="Contingencia",
        piso=8,
        exige_inspeccion=False,
        tope_carga_enfermeria=6,
        enfermeras_en_turno=0,
        tipo_cama="general",
    )
    areas["contingencia"] = area_cont
    db.add(area_cont)
    db.flush()

    for tipo, codigo, nombre, cuenta, sale, oferta in ESTADOS_INICIALES:
        db.add(
            EstadoOperativo(
                id=f"est-{tipo}-{codigo}",
                hospital_id=HOSPITAL_ID,
                tipo_recurso=tipo,
                codigo=codigo,
                nombre=nombre,
                cuenta_ocupada=cuenta,
                sale_denominador=sale,
                es_ofertable=oferta,
            )
        )
    for tipo, accion, origen, destino in TRANSICIONES_INICIALES:
        db.add(
            TransicionEstado(
                id=_nid(),
                hospital_id=HOSPITAL_ID,
                tipo_recurso=tipo,
                accion=accion,
                origen=origen,
                destino=destino,
            )
        )
    responsabilidades: dict[str, Responsabilidad] = {}
    for accion in CATALOGO:
        fila = Responsabilidad(
            id=f"resp-{accion.codigo}",
            hospital_id=HOSPITAL_ID,
            codigo=accion.codigo,
            descripcion=accion.descripcion,
            accion=accion.codigo,
            critica=accion.critica,
            exige_rfid=accion.exige_rfid,
            rostro_si_camara=accion.rostro_si_camara,
            activa=True,
        )
        responsabilidades[accion.codigo] = fila
        db.add(fila)

    for pid, nombre, cargo, especialidad, area, turno, identificacion, sistema, rostro in PERSONAS:
        db.add(
            Persona(
                id=pid,
                hospital_id=HOSPITAL_ID,
                nombre=nombre,
                cargo=cargo,
                especialidad=especialidad,
                area_id=areas[area].id if area else None,
                turno=turno,
                identificacion=identificacion,
                activa=True,
                es_sistema=sistema,
                consentimiento_rostro=rostro,
            )
        )
    db.flush()
    for pid, _nombre, _cargo, _especialidad, _area, _turno, _identificacion, _sistema, rostro in PERSONAS:
        token = ROSTER_TOKEN.get(pid, f"rfid-{pid}")
        db.add(Credencial(id=f"cred-rfid-{pid}", persona_id=pid, tipo="rfid", huella=huella(token)))
        db.add(Credencial(id=f"cred-clave-{pid}", persona_id=pid, tipo="clave", huella=huella(token.replace("rfid-", ""))))
        if rostro:
            db.add(Credencial(id=f"cred-rostro-{pid}", persona_id=pid, tipo="rostro", huella=huella("rostro-perez")))
    db.flush()

    for pid, acciones in ASIGNACIONES.items():
        for item in acciones:
            if isinstance(item, tuple):
                accion, area = item
            else:
                accion, area = item, None
            db.add(
                AsignacionResponsabilidad(
                    id=_nid(),
                    hospital_id=HOSPITAL_ID,
                    persona_id=pid,
                    responsabilidad_id=responsabilidades[accion].id,
                    area_id=areas[area].id if area else None,
                    turno=None,
                    tipo_recurso=None,
                    vigencia_inicio=None,
                    vigencia_fin=None,
                    activa=True,
                )
            )

    ocupacion_i = 0
    for codigo, _nombre, piso, n, tipo, _ins, _tope, _enf, mix, inicio, indice in PLANTA:
        if n == 0:
            continue
        ancho = 3 if inicio >= 100 else 3
        for i, estado in enumerate(_plan(*mix, indice)):
            numero = inicio + i
            cama_codigo = f"C-{piso}-{numero:0{ancho}d}" if inicio >= 100 or piso == 3 else f"C-{piso}-{numero:03d}"
            if piso == 3:
                cama_codigo = f"C-3-{numero}"
            habitacion_codigo = cama_codigo.split("-")[-1]
            hab = Habitacion(
                id=f"hab-{cama_codigo}",
                hospital_id=HOSPITAL_ID,
                area_id=areas[codigo].id,
                codigo=habitacion_codigo,
                piso=piso,
            )
            db.add(hab)
            recurso = Recurso(
                id=f"rec-{cama_codigo}",
                hospital_id=HOSPITAL_ID,
                tipo="cama",
                codigo=cama_codigo,
                nombre=f"Cama {cama_codigo}",
                area_id=areas[codigo].id,
                habitacion_id=hab.id,
                tipo_cama=tipo,
                es_contingencia=False,
                contingencia_abierta=False,
                activa=True,
            )
            db.add(recurso)
            db.flush()
            cuando = ahora
            detalle = {}
            alias = None
            episodio_id = None
            ocupada_desde = None
            if estado == "ocupada":
                ocupacion_i += 1
                servicio = SERVICIO_AREA[codigo]
                abierto = ahora - timedelta(hours=6 + (ocupacion_i % 5))
                alias = f"Paciente sintético {cama_codigo}"
                identificador = f"PAC-{cama_codigo}"
                episodio_id = f"ep-{cama_codigo}"
                db.add(Paciente(id=f"pac-{cama_codigo}", hospital_id=HOSPITAL_ID, alias=alias, identificador=identificador))
                db.flush()
                db.add(
                    Episodio(
                        id=episodio_id,
                        hospital_id=HOSPITAL_ID,
                        paciente_id=f"pac-{cama_codigo}",
                        alias_paciente=alias,
                        servicio=servicio,
                        motivo_operativo=servicio.replace("_", " "),
                        tipo_cama=tipo,
                        area_id=areas[codigo].id,
                        estado="hospitalizado",
                        avalada=True,
                        reingreso=False,
                        cama_id=recurso.id,
                        abierto_en=abierto,
                    )
                )
                ocupada_desde = abierto
            elif estado == "en_limpieza":
                cuando = instante(6, 20)
                detalle = {"limpieza_inicio": cuando.isoformat()}
            elif estado == "pendiente_limpieza":
                cuando = instante(6, 0)
            db.flush()
            gemelo = _gemelo(
                recurso, estado, cuando,
                episodio_id=episodio_id, alias_paciente=alias, ocupada_desde=ocupada_desde, detalle=detalle,
            )
            db.add(gemelo)
            _genesis(db, recurso, gemelo, instante(5, 0))

    for i in range(1, 13):
        codigo = f"C-0-{i:03d}"
        hab = Habitacion(id=f"hab-{codigo}", hospital_id=HOSPITAL_ID, area_id=area_cont.id, codigo=f"{i:03d}", piso=8)
        db.add(hab)
        recurso = Recurso(
            id=f"rec-{codigo}", hospital_id=HOSPITAL_ID, tipo="cama", codigo=codigo, nombre=f"Contingencia {codigo}",
            area_id=area_cont.id, habitacion_id=hab.id, tipo_cama="general",
            es_contingencia=True, contingencia_abierta=False, activa=True,
        )
        db.add(recurso)
        gemelo = _gemelo(recurso, "bloqueada", ahora)
        db.add(gemelo)
        _genesis(db, recurso, gemelo, instante(5, 0))

    for codigo, estado in QUIROFANOS:
        recurso = Recurso(
            id=f"rec-{codigo}", hospital_id=HOSPITAL_ID, tipo="quirofano", codigo=codigo, nombre=f"Quirófano {codigo[-1]}",
            area_id=areas["bloque"].id, habitacion_id=None, tipo_cama=None,
            es_contingencia=False, contingencia_abierta=False, activa=True,
        )
        db.add(recurso)
        cuando = instante(6, 20) if estado == "en_limpieza" else ahora
        detalle = {"limpieza_inicio": cuando.isoformat()} if estado == "en_limpieza" else {}
        gemelo = _gemelo(recurso, estado, cuando, detalle=detalle)
        db.add(gemelo)
        _genesis(db, recurso, gemelo, instante(5, 0))

    for i in range(1, 9):
        codigo = f"EQ-{i}"
        estado = "en_mantenimiento" if i == 8 else "disponible"
        area = areas["uci"] if i <= 2 else areas["bloque"]
        recurso = Recurso(
            id=f"rec-{codigo}", hospital_id=HOSPITAL_ID, tipo="equipo", codigo=codigo, nombre=f"Equipo {codigo}",
            area_id=area.id, habitacion_id=None, tipo_cama=None,
            es_contingencia=False, contingencia_abierta=False, activa=True,
        )
        db.add(recurso)
        gemelo = _gemelo(recurso, estado, ahora)
        db.add(gemelo)
        _genesis(db, recurso, gemelo, instante(5, 0))

    for pid, nombre, _cargo, _esp, area, _turno, _ident, sistema, _rostro in PERSONAS:
        if sistema:
            continue
        recurso = Recurso(
            id=f"rec-{pid}", hospital_id=HOSPITAL_ID, tipo="personal", codigo=nombre, nombre=nombre,
            area_id=areas[area].id if area else None, habitacion_id=None, tipo_cama=None,
            es_contingencia=False, contingencia_abierta=False, activa=True, persona_id=pid,
        )
        db.add(recurso)
        gemelo = _gemelo(recurso, "disponible", ahora)
        db.add(gemelo)
        _genesis(db, recurso, gemelo, instante(5, 0))

    estaciones = [
        ("torre-muro", "Torre del turno", None, False, False, False),
        ("est-admisiones", "Estación de admisiones", "urgencias", True, False, False),
        ("est-piso3", "Estación del piso 3", "cirugia", True, False, False),
        ("est-bloque", "Estación del bloque quirúrgico", "bloque", True, True, True),
        ("est-aseo-bloque", "Estación de aseo del bloque", "bloque", True, False, False),
        ("est-aseo-med", "Estación de aseo de medicina", "medicina", True, False, False),
        ("est-uci", "Estación de UCI", "uci", True, False, False),
        ("est-mant", "Estación de mantenimiento", None, True, False, False),
    ]
    for codigo, nombre, area, rfid, camara, rostro in estaciones:
        db.add(
            EstacionDispositivo(
                id=codigo, hospital_id=HOSPITAL_ID, codigo=codigo, nombre=nombre,
                area_id=areas[area].id if area else None,
                tiene_rfid=rfid, tiene_camara=camara, reconocimiento_facial=rostro,
            )
        )
    for tipo, estado in CONECTORES:
        db.add(
            Conector(
                id=f"con-{tipo}", hospital_id=HOSPITAL_ID, tipo=tipo, estado=estado,
                ultimo_hecho_en=None, ultimo_error=None, detalle={},
            )
        )
    db.add(
        ModeloVersion(
            id="modelo-estancia-v001", hospital_id=HOSPITAL_ID, nombre="estancia",
            version="estancia-heuristica-v001", estado="produccion",
            aprobada_por="Q. Nieto", aprobada_en=instante(5, 0),
            notas="Base por servicio y ajuste postoperatorio. Transparente y reemplazable.",
        )
    )
    db.add(
        ModeloVersion(
            id="modelo-estancia-v002", hospital_id=HOSPITAL_ID, nombre="estancia",
            version="estancia-heuristica-v002", estado="espera",
            notas="Misma familia heurística. No entra a producción sin aprobación.",
        )
    )
    db.flush()
    asegurar_recorrido(db, HOSPITAL_ID, instante(5, 0))


ROSTER += [
    {"persona_id": pid, "nombre": nombre, "cargo": cargo, "rfid": token}
    for pid, nombre, cargo, _esp, _area, token, sistema in PERSONAL_RECORRIDO
    if not sistema
]

ROSTER_TOKEN = {fila["persona_id"]: fila["rfid"] for fila in ROSTER}
ROSTER_TOKEN.update({"p-as400": "rfid-as400", "p-db2": "rfid-db2", "p-ble": "rfid-ble"})
