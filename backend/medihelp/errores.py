class ErrorOperativo(Exception):
    def __init__(self, mensaje: str, codigo: str = "operacion"):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo = codigo
