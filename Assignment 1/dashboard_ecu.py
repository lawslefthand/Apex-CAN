import argparse
import time
import can

from can_config import CAN_INTERFACE, ID_SPEED, ID_RPM, ID_TEMPERATURE, ID_UNKNOWN, decode_speed, decode_rpm, decode_temperature

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--filter", choices=("all", "speed", "rpm"), default="all")
    parser.add_argument("--timeout", type=float, default=3.0)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be greater than zero")

    filters = None
    if args.filter == "speed":
        filters = [{"can_id": ID_SPEED, "can_mask": 0x7FF, "extended": False}]
    elif args.filter == "rpm":
        filters = [{"can_id": ID_RPM, "can_mask": 0x7FF, "extended": False}]

    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE, can_filters=filters, fd=True)
    speed = rpm = temp = None
    startup = time.monotonic()
    last_speed = None
    print(f"Dashboard ECU online; filter={args.filter}")

    try:
        while True:
            msg = bus.recv(timeout=0.2)
            now = time.monotonic()
            if msg is not None:
                if msg.arbitration_id == ID_SPEED and len(msg.data) >= 2:
                    speed = decode_speed(msg.data)
                    last_speed = now
                elif msg.arbitration_id == ID_RPM and len(msg.data) >= 2:
                    rpm = decode_rpm(msg.data)
                elif msg.arbitration_id == ID_TEMPERATURE and len(msg.data) >= 1:
                    temp = decode_temperature(msg.data)
                elif msg.arbitration_id == ID_UNKNOWN:
                    print(f"Unknown CAN message received: 0x{msg.arbitration_id:X}")
                elif msg.is_fd:
                    print(f"CAN FD received: 0x{msg.arbitration_id:X} {msg.data.hex(' ').upper()}")

            print("\033[2J\033[H", end="")
            print("--------------------------------")
            print("          VEHICLE DASHBOARD")
            print("--------------------------------")
            print(f"Speed       : {speed:.1f} km/h" if speed is not None else "Speed       : N/A")
            print(f"Engine RPM  : {rpm}" if rpm is not None else "Engine RPM  : N/A")
            print(f"Temperature : {temp} C" if temp is not None else "Temperature : N/A")

            if args.filter in ("all", "speed"):
                reference = last_speed if last_speed is not None else startup
                if now - reference > args.timeout:
                    print("\nWARNING: Vehicle ECU Offline")
                elif last_speed is None:
                    print("\nWaiting for Vehicle ECU...")
            print("--------------------------------")
            print(f"Filter: {args.filter}")
    except KeyboardInterrupt:
        print("\nDashboard ECU stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
