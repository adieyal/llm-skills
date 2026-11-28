import unittest

from starter_app.composition import build_reservations
from starter_app.modules.reservations import ReservationRejected, Reservations
from starter_app.modules.reservations.domain import remaining_after_reservation
from starter_app.persistence.stock import InMemoryStock


class FakeStock:
    def __init__(self):
        self.units = 5

    def available(self):
        return self.units

    def save_available(self, units):
        self.units = units


class ReservationTests(unittest.TestCase):
    def test_domain_accepts_available_units_and_rejects_invalid_quantities(self):
        self.assertEqual(remaining_after_reservation(5, 2), 3)
        for requested in (0, -1, 6):
            with self.subTest(requested=requested), self.assertRaises(ReservationRejected):
                remaining_after_reservation(5, requested)

    def test_facade_persists_the_remaining_quantity(self):
        stock = FakeStock()
        result = Reservations(stock=stock).reserve(2)
        self.assertEqual(result.remaining, 3)
        self.assertEqual(stock.units, 3)

    def test_rejection_does_not_write(self):
        stock = FakeStock()
        with self.assertRaises(ReservationRejected):
            Reservations(stock=stock).reserve(6)
        self.assertEqual(stock.units, 5)

    def test_adapter_and_composition(self):
        stock = InMemoryStock(5)
        stock.save_available(3)
        self.assertEqual(stock.available(), 3)
        reservations = build_reservations(5)
        self.assertEqual(reservations.reserve(2).remaining, 3)
        self.assertEqual(reservations.reserve(1).remaining, 2)
