import argparse
import math
import random
import time
import can

from can_config import CAN_INTERFACE, DEFAULT_RATE, ID_SPEED, ID_RPM, ID_TEMPERATURE, ID_UNKNOWN, ID_CAN_FD, encode_speed, encode_rpm, encode_temperature

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rate", type=float, default=DEFAULT_RATE)
    parser.add_argument("--unknown", action="store_true")
    parser.add_argument("--fd", action="store_true")
    args = parser.parse_args()
    if args.rate <= 0:
        parser.error("--rate must be greater than zero")

    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE, fd=True)
    print(f"Vehicle ECU online on {CAN_INTERFACE} at {args.rate:g} cycles/s")
    start = time.monotonic()

    try:
        while True:
            t = time.monotonic() - start
            speed = max(0.0, min(120.0, 60 + 35 * math.sin(t / 8) + random.uniform(-2, 2)))
            rpm = max(800, min(5000, round(1800 + speed * 25 + random.uniform(-80, 80))))
            temp = max(20, min(120, round(85 + 5 * math.sin(t / 20) + random.uniform(-0.5, 0.5))))

            frames = [
                can.Message(arbitration_id=ID_SPEED, data=encode_speed(speed), is_extended_id=False),
                can.Message(arbitration_id=ID_RPM, data=encode_rpm(rpm), is_extended_id=False),
                can.Message(arbitration_id=ID_TEMPERATURE, data=encode_temperature(temp), is_extended_id=False)
            ]
            if args.unknown:
                frames.append(can.Message(arbitration_id=ID_UNKNOWN, data=bytes([0x12, 0x34, 0x56, 0x78]), is_extended_id=False))
            if args.fd:
                frames.append(can.Message(arbitration_id=ID_CAN_FD, data=bytes(range(16)), is_extended_id=False, is_fd=True))

            for frame in frames:
                bus.send(frame)

            print(f"Speed={speed:.1f} km/h | RPM={rpm} | Coolant={temp} C")
            time.sleep(1 / args.rate)
    except KeyboardInterrupt:
        print("\nVehicle ECU stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
