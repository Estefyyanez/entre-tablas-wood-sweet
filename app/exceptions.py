"""Jerarquia de excepciones de dominio para ENTRE TABLAS."""


class NegocioError(Exception):
    """Excepcion base para errores de reglas de negocio de ENTRE TABLAS."""

    def __init__(self, mensaje: str, codigo: str = "negocio_error") -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo = codigo


class StockInsuficienteError(NegocioError):
    """Se lanza cuando el stock de un producto o extra no cubre la solicitud."""

    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje, codigo="stock_insuficiente")


class ReservaNoDisponibleError(NegocioError):
    """Se lanza cuando una fecha o franja horaria no admite mas reservas."""

    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje, codigo="reserva_no_disponible")


class ConfiguracionPedidoError(NegocioError):
    """Se lanza cuando los parametros del configurador son invalidos o inconsistentes."""

    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje, codigo="configuracion_pedido_invalida")


class TransicionEstadoError(NegocioError):
    """Se lanza cuando se intenta una transicion de estado no permitida en un pedido."""

    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje, codigo="transicion_estado_invalida")
