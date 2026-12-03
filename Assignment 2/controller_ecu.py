import time
import can

from greenhouse_config import CAN_INTERFACE, ID_AIR_TEMP, ID_HUMIDITY, ID_SOIL, ID_LIGHT, ID_FAN_CMD, ID_PUMP_CMD, ID_GROWLIGHT_CMD, ID_ALARM_CMD, ID_ACTUATOR_STATUS

def main():
    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE)
    values = {"temp": None, "humidity": None, "soil": None, "light": None}
    last_sensor = {}
    previous_commands = {}
    print("Controller ECU online")

    def send_if_changed(can_id, value):
        if previous_commands.get(can_id) != value:
            bus.send(can.Message(arbitration_id=can_id, data=bytes([value]), is_extended_id=False))
            previous_commands[can_id] = value

    try:
        while True:
            msg = bus.recv(timeout=0.2)
            now = time.monotonic()
            if msg is not None:
                cid = msg.arbitration_id
                if cid == ID_AIR_TEMP and len(msg.data) >= 2:
                    values["temp"] = int.from_bytes(msg.data[:2], "big", signed=True) / 10
                    last_sensor["temp"] = now
                elif cid == ID_HUMIDITY and len(msg.data) >= 2:
                    values["humidity"] = int.from_bytes(msg.data[:2], "big", signed=True) / 10
                    last_sensor["humidity"] = now
                elif cid == ID_SOIL and len(msg.data) >= 1:
                    values["soil"] = msg.data[0]
                    last_sensor["soil"] = now
                elif cid == ID_LIGHT and len(msg.data) >= 1:
                    values["light"] = msg.data[0]
                    last_sensor["light"] = now
                elif cid == ID_ACTUATOR_STATUS:
                    print(f"Actuator status: {msg.data.hex(' ').upper()}")

            temp = values["temp"]
            humidity = values["humidity"]
            soil = values["soil"]
            light = values["light"]

            fan = 1 if temp is not None and temp > 29 else 0
            pump = 1 if soil is not None and soil < 40 else 0
            growlight = 1 if light is not None and light < 35 else 0

            invalid = (
                (temp is not None and not 0 <= temp <= 60) or
                (humidity is not None and not 0 <= humidity <= 100) or
                (soil is not None and not 0 <= soil <= 100) or
                (light is not None and not 0 <= light <= 100)
            )
            stale = any(now - last_sensor.get(key, 0) > 3 for key in ("temp", "humidity", "soil", "light"))
            alarm = 1 if invalid or stale else 0

            send_if_changed(ID_FAN_CMD, fan)
            send_if_changed(ID_PUMP_CMD, pump)
            send_if_changed(ID_GROWLIGHT_CMD, growlight)
            send_if_changed(ID_ALARM_CMD, alarm)

            print("\033[2J\033[H", end="")
            print("SMART GREENHOUSE — CONTROLLER")
            print(f"Air temperature : {temp if temp is not None else 'N/A'} C")
            print(f"Humidity        : {humidity if humidity is not None else 'N/A'} %")
            print(f"Soil moisture   : {soil if soil is not None else 'N/A'} %")
            print(f"Light level     : {light if light is not None else 'N/A'} %")
            print(f"Fan             : {'ON' if fan else 'OFF'}")
            print(f"Water pump      : {'ON' if pump else 'OFF'}")
            print(f"Grow light      : {'ON' if growlight else 'OFF'}")
            print(f"Alarm           : {'ACTIVE' if alarm else 'CLEAR'}")
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nController ECU stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
