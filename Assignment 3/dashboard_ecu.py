import argparse
import time
import can
import cantools

CAN_INTERFACE = "vcan0"
DBC_PATH = "vehicle.dbc"
MESSAGE_NAME = "VehicleData"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=3.0)
    args = parser.parse_args()
    database = cantools.database.load_file(DBC_PATH)
    message_definition = database.get_message_by_name(MESSAGE_NAME)
    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE)
    last_message = None
    values = None
    print("DBC-decoding Dashboard online")

    try:
        while True:
            msg = bus.recv(timeout=0.2)
            now = time.monotonic()
            if msg is not None and msg.arbitration_id == message_definition.frame_id:
                try:
                    values = database.decode_message(msg.arbitration_id, msg.data)
                    last_message = now
                except (ValueError, KeyError) as error:
                    print(f"DBC decode error: {error}")

            print("\033[2J\033[H", end="")
            print("----------------------------------------")
            print("       DBC VEHICLE MONITOR")
            print("----------------------------------------")
            if values is None:
                print("Waiting for Vehicle ECU...")
            else:
                print(f"Speed               : {values['VehicleSpeed']:.1f} km/h")
                print(f"Engine RPM          : {values['EngineRPM']:.0f} rpm")
                print(f"Coolant Temperature : {values['CoolantTemperature']:.1f} degC")
                print(f"Fuel Level          : {values['FuelLevel']:.1f} %")
                print(f"Battery Voltage     : {values['BatteryVoltage']:.2f} V")
            if last_message is None or now - last_message > args.timeout:
                print("\nWARNING: Vehicle ECU Offline")
            print("----------------------------------------")
    except KeyboardInterrupt:
        print("\nDashboard stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
