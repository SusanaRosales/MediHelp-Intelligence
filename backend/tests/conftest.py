import pytest

from medihelp.db import crear_motor, crear_tablas, fabrica_de
from medihelp.institucion.semilla import sembrar
from medihelp.publicacion import PublicadorMemoria
from medihelp.reloj import RelojVirtual
from medihelp.tiempo import instante


@pytest.fixture
def plataforma():
    motor = crear_motor("sqlite://")
    crear_tablas(motor)
    fabrica = fabrica_de(motor)
    db = fabrica()
    sembrar(db)
    db.commit()
    reloj = RelojVirtual(instante(6, 40))
    yield db, reloj, PublicadorMemoria()
    db.close()
    motor.dispose()
