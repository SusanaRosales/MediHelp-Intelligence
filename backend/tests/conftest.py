import pytest

from medihelp.db import crear_motor, crear_tablas, fabrica_de
from medihelp.historia.servicio import asegurar_historia
from medihelp.institucion.semilla import HOSPITAL_ID, sembrar
from medihelp.publicacion import PublicadorMemoria
from medihelp.recorrido.servicio import asegurar_recorrido
from medihelp.reloj import RelojVirtual
from medihelp.tiempo import instante


@pytest.fixture
def plataforma():
    motor = crear_motor("sqlite://")
    crear_tablas(motor)
    fabrica = fabrica_de(motor)
    db = fabrica()
    sembrar(db)
    asegurar_recorrido(db, HOSPITAL_ID, instante(6, 40))
    asegurar_historia(db, HOSPITAL_ID, instante(6, 40))
    db.commit()
    reloj = RelojVirtual(instante(6, 40))
    yield db, reloj, PublicadorMemoria()
    db.close()
    motor.dispose()
