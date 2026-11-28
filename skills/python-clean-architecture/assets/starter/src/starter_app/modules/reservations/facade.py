from .application import ReserveStock
from .contracts import ReservationResult
from .ports import Stock


class Reservations:
    def __init__(self, *, stock: Stock):
        self._reserve = ReserveStock(stock=stock)

    def reserve(self, units: int) -> ReservationResult:
        return self._reserve.execute(units)
