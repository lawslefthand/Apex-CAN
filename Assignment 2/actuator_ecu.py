import time
import can

from greenhouse_config import CAN_INTERFACE, ID_FAN_CMD, ID_PUMP_CMD, ID_GROWLIGHT_CMD, ID_ALARM_CMD, ID_ACTUATOR_STATUS

def main():
    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE)
    states = {ID_FAN_CMD: 0, ID_PUMP_CMD: 0, ID_GROWLIGHT_CMD: 0, ID_ALARM_CMD: 0}
    last_report = 0.0
    print("Actuator ECU online")

    try:
        while True:
            msg = bus.recv(timeout=0.2)
            if msg is not None and msg.arbitration_id in states and len(msg.data) >= 1:
                states[msg.arbitration_id] = 1 if msg.data[0] else 0
                print(f"Actuator command 0x{msg.arbitration_id:X} -> {states[msg.arbitration_id]}")

            now = time.monotonic()
            if now - last_report >= 1.0:
                payload = bytes([
                    states[ID_FAN_CMD],
                    states[ID_PUMP_CMD],
                    states[ID_GROWLIGHT_CMD],
                    states[ID_ALARM_CMD]
                ])
                bus.send(can.Message(arbitration_id=ID_ACTUATOR_STATUS, data=payload, is_extended_id=False))
                last_report = now
    except KeyboardInterrupt:
        print("\nActuator ECU stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
