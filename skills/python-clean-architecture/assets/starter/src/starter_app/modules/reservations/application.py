from .contracts import ReservationResult
from .domain import remaining_after_reservation
from .ports import Stock


class ReserveStock:
    def __init__(self, *, stock: Stock):
        self._stock = stock

    def execute(self, units: int) -> ReservationResult:
        remaining = remaining_after_reservation(self._stock.available(), units)
        self._stock.save_available(remaining)
        return ReservationResult(remaining)
