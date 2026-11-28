import argparse

from starter_app.composition import build_reservations
from starter_app.modules.reservations import ReservationRejected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("available", type=int)
    parser.add_argument("requested", type=int)
    args = parser.parse_args()
    reservations = build_reservations(args.available)
    try:
        result = reservations.reserve(args.requested)
    except ReservationRejected as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Remaining units: {result.remaining}")


if __name__ == "__main__":
    main()
