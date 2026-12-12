from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AccionBase:
    codigo: str
    descripcion: str
    critica: bool = False
    exige_rfid: bool = False
    rostro_si_camara: bool = False
    tipo_recurso: str | None = None


# Catálogo inicial. En ejecución la vigencia, el alcance y la criticidad se leen
# de la institución: esta lista solo siembra la configuración.
CATALOGO: tuple[AccionBase, ...] = (
    AccionBase("registrar_paciente", "Registrar paciente y abrir el episodio"),
    AccionBase("avalar_hospitalizacion", "Avalar la hospitalización", critica=True),
    AccionBase("asignar_cama", "Asignar o reservar una cama", critica=True, tipo_recurso="cama"),
    AccionBase("confirmar_atencion", "Confirmar la llegada y el inicio de atención", tipo_recurso="cama"),
    AccionBase("registrar_egreso", "Registrar el egreso", critica=True, tipo_recurso="cama"),
    AccionBase("iniciar_limpieza", "Iniciar la limpieza", tipo_recurso="cama"),
    AccionBase("cerrar_limpieza", "Cerrar la limpieza"),
    AccionBase("validar_limpieza", "Validar la inspección de la habitación"),
    AccionBase("iniciar_mantenimiento", "Iniciar mantenimiento"),
    AccionBase("cerrar_mantenimiento", "Cerrar y validar el mantenimiento", critica=True, exige_rfid=True),
    AccionBase("programar_cirugia", "Programar una cirugía", tipo_recurso="quirofano"),
    AccionBase(
        "iniciar_cirugia",
        "Iniciar una cirugía asignada",
        critica=True,
        exige_rfid=True,
        rostro_si_camara=True,
        tipo_recurso="quirofano",
    ),
    AccionBase("cerrar_cirugia", "Cerrar una cirugía", critica=True, exige_rfid=True, tipo_recurso="quirofano"),
    AccionBase("confirmar_anestesia", "Confirmar disponibilidad de anestesia", tipo_recurso="quirofano"),
    AccionBase("iniciar_anestesia", "Iniciar la participación de anestesia", critica=True, exige_rfid=True, tipo_recurso="quirofano"),
    AccionBase("cerrar_anestesia", "Cerrar la participación de anestesia", tipo_recurso="quirofano"),
    AccionBase("registrar_consideracion", "Registrar una consideración del médico sobre la estancia"),
    AccionBase("indicar_alta", "Indicar un alta operativa sin egresar la cama", tipo_recurso="cama"),
    AccionBase("ingreso_origen", "Incorporar un ingreso del sistema de origen"),
    AccionBase("priorizar_limpieza", "Priorizar limpiezas para recuperar oferta"),
    AccionBase("abrir_contingencia", "Abrir camas de contingencia ya configuradas", critica=True),
    AccionBase("liberar_reserva", "Liberar una reserva", critica=True, tipo_recurso="cama"),
    AccionBase("bloquear_cama", "Bloquear una cama", critica=True, tipo_recurso="cama"),
    AccionBase("desbloquear_cama", "Devolver una cama bloqueada a la oferta", tipo_recurso="cama"),
    AccionBase("compensar", "Registrar una corrección sin borrar el hecho anterior", critica=True),
    AccionBase("incorporar_censo", "Incorporar una lectura de censo"),
    AccionBase("equipo_visto", "Registrar la ubicación operativa de un equipo", tipo_recurso="equipo"),
    AccionBase("aprobar_recomendacion", "Aprobar o rechazar una recomendación de capacidad", critica=True),
    AccionBase("aprobar_modelo", "Aprobar un modelo para producción", critica=True),
    AccionBase("administrar_config", "Administrar personas, responsabilidades y conectores"),
    AccionBase("operar_simulacion", "Correr o reiniciar la jornada de demostración"),
    AccionBase("consultar_cupo", "Consultar el cupo de urgencia de la sede"),
)

ACCIONES = {accion.codigo: accion for accion in CATALOGO}

# (tipo_recurso, accion, origen, destino). La semilla las copia a la institución.
# El núcleo, al aplicar, lee la tabla de la institución, no esta tupla.
TRANSICIONES_INICIALES: tuple[tuple[str, str, str, str], ...] = (
    ("cama", "asignar_cama", "disponible", "reservada"),
    ("cama", "confirmar_atencion", "reservada", "ocupada"),
    ("cama", "ingreso_origen", "disponible", "ocupada"),
    ("cama", "registrar_egreso", "ocupada", "pendiente_limpieza"),
    ("cama", "iniciar_limpieza", "pendiente_limpieza", "en_limpieza"),
    ("cama", "cerrar_limpieza", "en_limpieza", "disponible"),
    ("cama", "cerrar_limpieza", "en_limpieza", "pendiente_inspeccion"),
    ("cama", "validar_limpieza", "pendiente_inspeccion", "disponible"),
    ("cama", "iniciar_mantenimiento", "disponible", "en_mantenimiento"),
    ("cama", "iniciar_mantenimiento", "pendiente_limpieza", "en_mantenimiento"),
    ("cama", "iniciar_mantenimiento", "pendiente_inspeccion", "en_mantenimiento"),
    ("cama", "cerrar_mantenimiento", "en_mantenimiento", "disponible"),
    ("cama", "cerrar_mantenimiento", "en_mantenimiento", "pendiente_inspeccion"),
    ("cama", "bloquear_cama", "disponible", "bloqueada"),
    ("cama", "desbloquear_cama", "bloqueada", "disponible"),
    ("cama", "liberar_reserva", "reservada", "disponible"),
    ("cama", "abrir_contingencia", "bloqueada", "disponible"),
    ("cama", "priorizar_limpieza", "pendiente_limpieza", "pendiente_limpieza"),
    ("cama", "priorizar_limpieza", "ocupada", "ocupada"),
    ("cama", "indicar_alta", "ocupada", "ocupada"),
    ("cama", "compensar", "pendiente_limpieza", "ocupada"),
    ("cama", "compensar", "reservada", "disponible"),
    ("cama", "compensar", "ocupada", "reservada"),
    ("quirofano", "programar_cirugia", "disponible", "programado"),
    ("quirofano", "iniciar_cirugia", "programado", "en_cirugia"),
    ("quirofano", "iniciar_cirugia", "en_preparacion", "en_cirugia"),
    ("quirofano", "cerrar_cirugia", "en_cirugia", "en_limpieza"),
    ("quirofano", "iniciar_limpieza", "en_limpieza", "en_limpieza"),
    ("quirofano", "iniciar_limpieza", "en_recuperacion", "en_limpieza"),
    ("quirofano", "cerrar_limpieza", "en_limpieza", "disponible"),
    ("quirofano", "iniciar_mantenimiento", "disponible", "en_mantenimiento"),
    ("quirofano", "cerrar_mantenimiento", "en_mantenimiento", "disponible"),
    ("quirofano", "confirmar_anestesia", "programado", "programado"),
    ("quirofano", "iniciar_anestesia", "en_cirugia", "en_cirugia"),
    ("quirofano", "compensar", "en_cirugia", "programado"),
    ("personal", "programar_cirugia", "disponible", "asignado"),
    ("personal", "iniciar_cirugia", "disponible", "en_cirugia"),
    ("personal", "iniciar_cirugia", "asignado", "en_cirugia"),
    ("personal", "cerrar_cirugia", "en_cirugia", "asignado"),
    ("personal", "confirmar_atencion", "disponible", "en_atencion"),
    ("personal", "confirmar_atencion", "asignado", "en_atencion"),
    ("personal", "registrar_egreso", "en_atencion", "disponible"),
    ("personal", "iniciar_anestesia", "disponible", "en_cirugia"),
    ("personal", "iniciar_anestesia", "asignado", "en_cirugia"),
    ("personal", "cerrar_anestesia", "en_cirugia", "asignado"),
    ("personal", "confirmar_anestesia", "disponible", "asignado"),
    ("equipo", "iniciar_mantenimiento", "disponible", "en_mantenimiento"),
    ("equipo", "iniciar_mantenimiento", "asignado", "en_mantenimiento"),
    ("equipo", "cerrar_mantenimiento", "en_mantenimiento", "disponible"),
    ("equipo", "equipo_visto", "disponible", "disponible"),
)

ESTADOS_INICIALES: tuple[tuple[str, str, str, bool, bool, bool], ...] = (
    # tipo, codigo, nombre, cuenta_ocupada, sale_denominador, es_ofertable
    ("cama", "disponible", "Disponible", False, False, True),
    ("cama", "reservada", "Reservada", False, False, False),
    ("cama", "ocupada", "Ocupada", True, False, False),
    ("cama", "pendiente_limpieza", "Pendiente de limpieza", False, False, False),
    ("cama", "en_limpieza", "En limpieza", False, False, False),
    ("cama", "pendiente_inspeccion", "Pendiente de inspección", False, False, False),
    ("cama", "en_mantenimiento", "En mantenimiento", False, True, False),
    ("cama", "bloqueada", "Bloqueada", False, True, False),
    ("cama", "pendiente_asignacion", "Pendiente de asignación", False, False, False),
    ("quirofano", "disponible", "Disponible", False, False, True),
    ("quirofano", "programado", "Programado", False, False, False),
    ("quirofano", "en_preparacion", "En preparación", False, False, False),
    ("quirofano", "en_cirugia", "En cirugía", False, False, False),
    ("quirofano", "en_recuperacion", "En recuperación", False, False, False),
    ("quirofano", "en_limpieza", "En limpieza", False, False, False),
    ("quirofano", "en_mantenimiento", "En mantenimiento", False, False, False),
    ("quirofano", "fuera_de_servicio", "Fuera de servicio", False, False, False),
    ("personal", "disponible", "Disponible", False, False, True),
    ("personal", "asignado", "Asignado", False, False, False),
    ("personal", "en_atencion", "En atención", False, False, False),
    ("personal", "en_cirugia", "En cirugía", False, False, False),
    ("personal", "en_descanso", "En descanso", False, False, False),
    ("personal", "fuera_de_turno", "Fuera de turno", False, False, False),
    ("personal", "no_disponible", "No disponible", False, False, False),
    ("equipo", "disponible", "Disponible", False, False, True),
    ("equipo", "asignado", "Asignado", False, False, False),
    ("equipo", "en_mantenimiento", "En mantenimiento", False, False, False),
    ("equipo", "fuera_de_servicio", "Fuera de servicio", False, False, False),
)

SERVICIO_A_AREA = {
    "cirugia_general": ("cirugia", "general"),
    "medicina_interna": ("medicina", "general"),
    "urgencias": ("urgencias", "observacion"),
    "uci": ("uci", "uci"),
    "ginecologia": ("gineco", "general"),
    "pediatria": ("pediatria", "pediatrica"),
    "aislamiento": ("especial", "aislamiento"),
}

BASE_ESTANCIA_HORAS = {
    "cirugia_general": 46.0,
    "medicina_interna": 72.0,
    "urgencias": 18.0,
    "uci": 96.0,
    "ginecologia": 48.0,
    "pediatria": 36.0,
    "aislamiento": 80.0,
}

ACCIONES_CON_ASIGNACION = {
    "iniciar_cirugia": "cirujano",
    "cerrar_cirugia": "cirujano",
    "confirmar_anestesia": "anestesiologo",
    "iniciar_anestesia": "anestesiologo",
    "cerrar_anestesia": "anestesiologo",
}
