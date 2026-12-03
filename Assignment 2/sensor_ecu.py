import argparse
import math
import random
import time
import can

from greenhouse_config import CAN_INTERFACE, ID_AIR_TEMP, ID_HUMIDITY, ID_SOIL, ID_LIGHT, ID_ACTUATOR_STATUS

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rate", type=float, default=1.0)
    parser.add_argument("--bad-temp", action="store_true")
    parser.add_argument("--bad-humidity", action="store_true")
    args = parser.parse_args()
    if args.rate <= 0:
        parser.error("--rate must be positive")

    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE)
    start = time.monotonic()
    print("Sensor ECU online")
    try:
        while True:
            t = time.monotonic() - start
            temp = 25 + 5 * math.sin(t / 18) + random.uniform(-0.4, 0.4)
            humidity = 55 + 15 * math.sin(t / 23) + random.uniform(-1, 1)
            soil = 45 + 20 * math.sin(t / 30) + random.uniform(-1, 1)
            light = 60 + 30 * math.sin(t / 12)
            if args.bad_temp:
                temp = 200
            if args.bad_humidity:
                humidity = -10

            temp_raw = round(temp * 10)
            humidity_raw = round(humidity * 10)
            soil_raw = max(0, min(100, round(soil)))
            light_raw = max(0, min(100, round(light)))

            bus.send(can.Message(arbitration_id=ID_AIR_TEMP, data=temp_raw.to_bytes(2, "big", signed=True), is_extended_id=False))
            bus.send(can.Message(arbitration_id=ID_HUMIDITY, data=humidity_raw.to_bytes(2, "big", signed=True), is_extended_id=False))
            bus.send(can.Message(arbitration_id=ID_SOIL, data=bytes([soil_raw]), is_extended_id=False))
            bus.send(can.Message(arbitration_id=ID_LIGHT, data=bytes([light_raw]), is_extended_id=False))

            status = bus.recv(timeout=0.001)
            if status is not None and status.arbitration_id == ID_ACTUATOR_STATUS:
                print(f"Actuator status received: {status.data.hex(' ').upper()}")

            print(f"Air={temp:.1f} C Humidity={humidity:.1f}% Soil={soil_raw}% Light={light_raw}%")
            time.sleep(1 / args.rate)
    except KeyboardInterrupt:
        print("\nSensor ECU stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
