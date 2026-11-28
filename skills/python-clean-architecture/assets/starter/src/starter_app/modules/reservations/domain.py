from .contracts import ReservationRejected


def remaining_after_reservation(available: int, requested: int) -> int:
    if requested <= 0 or requested > available:
        raise ReservationRejected("Requested units must be positive and available")
    return available - requested
