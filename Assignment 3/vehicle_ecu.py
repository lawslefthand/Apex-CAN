import argparse
import math
import random
import time
import can
import cantools

CAN_INTERFACE = "vcan0"
DBC_PATH = "vehicle.dbc"
MESSAGE_NAME = "VehicleData"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rate", type=float, default=5.0)
    args = parser.parse_args()
    if args.rate <= 0:
        parser.error("--rate must be positive")

    database = cantools.database.load_file(DBC_PATH)
    message = database.get_message_by_name(MESSAGE_NAME)
    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE)
    start = time.monotonic()
    print(f"DBC-based Vehicle ECU online at {args.rate:g} Hz")

    try:
        while True:
            t = time.monotonic() - start
            speed = max(0, min(120, 60 + 35 * math.sin(t / 8) + random.uniform(-2, 2)))
            rpm = max(800, min(5000, int(1800 + speed * 25 + random.uniform(-80, 80))))
            coolant = max(20, min(120, 85 + 5 * math.sin(t / 20)))
            fuel = max(0, min(100, 75 - t / 180 + random.uniform(-0.2, 0.2)))
            voltage = max(11, min(15, 12.6 + 0.25 * math.sin(t / 15)))

            payload = message.encode({
                "VehicleSpeed": round(speed, 1),
                "EngineRPM": int(rpm),
                "CoolantTemperature": round(coolant, 1),
                "FuelLevel": round(fuel * 2) / 2,
                "BatteryVoltage": round(voltage, 2)
            })
            bus.send(can.Message(arbitration_id=message.frame_id, data=payload, is_extended_id=message.is_extended_frame))
            print(f"TX ID=0x{message.frame_id:X} {payload.hex(' ').upper()}")
            time.sleep(1 / args.rate)
    except KeyboardInterrupt:
        print("\nVehicle ECU stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
