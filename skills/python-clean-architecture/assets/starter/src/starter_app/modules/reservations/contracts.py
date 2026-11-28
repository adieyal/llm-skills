from dataclasses import dataclass


@dataclass(frozen=True)
class ReservationResult:
    remaining: int


class ReservationRejected(ValueError):
    pass
