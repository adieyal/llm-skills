from starter_app.modules.reservations.ports import Stock


class InMemoryStock(Stock):
    def __init__(self, available: int):
        self._available = available

    def available(self) -> int:
        return self._available

    def save_available(self, units: int) -> None:
        self._available = units
