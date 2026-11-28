from .modules.reservations import Reservations
from .persistence.stock import InMemoryStock


def build_reservations(available: int) -> Reservations:
    return Reservations(stock=InMemoryStock(available))
