import csv
import os
import time
from datetime import datetime, timezone
import can

from greenhouse_config import CAN_INTERFACE, ID_AIR_TEMP, ID_HUMIDITY, ID_SOIL, ID_LIGHT, ID_DIAGNOSTIC, ID_DIAGNOSTIC_HEARTBEAT

def main():
    os.makedirs("logs", exist_ok=True)
    log_path = "logs/diagnostic_events.csv"
    watched = {
        ID_AIR_TEMP: ("Air temperature", 3.0),
        ID_HUMIDITY: ("Humidity", 3.0),
        ID_SOIL: ("Soil moisture", 3.0),
        ID_LIGHT: ("Light level", 3.0)
    }
    last_seen = {}
    active_faults = set()
    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE)
    print("Diagnostic ECU online")

    try:
        with open(log_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if os.path.getsize(log_path) == 0:
                writer.writerow(["Timestamp_UTC", "Fault", "Detail", "Action"])
            while True:
                msg = bus.recv(timeout=0.2)
                now = time.monotonic()
                if msg is not None:
                    cid = msg.arbitration_id
                    if cid in watched:
                        last_seen[cid] = now
                        name = watched[cid][0]
                        value = None
                        if cid in (ID_AIR_TEMP, ID_HUMIDITY) and len(msg.data) >= 2:
                            value = int.from_bytes(msg.data[:2], "big", signed=True) / 10
                        elif len(msg.data):
                            value = msg.data[0]

                        invalid = False
                        if cid == ID_AIR_TEMP:
                            invalid = value is not None and not 0 <= value <= 60
                        elif cid == ID_HUMIDITY:
                            invalid = value is not None and not 0 <= value <= 100
                        elif cid in (ID_SOIL, ID_LIGHT):
                            invalid = value is not None and not 0 <= value <= 100

                        fault_key = f"RANGE_{cid:X}"
                        if invalid and fault_key not in active_faults:
                            active_faults.add(fault_key)
                            stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
                            detail = f"{name} invalid value: {value}"
                            print(f"FAULT: {detail}")
                            writer.writerow([stamp, fault_key, detail, "Controller should use safe output"])
                            f.flush()
                        elif not invalid and fault_key in active_faults:
                            active_faults.remove(fault_key)
                            stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
                            writer.writerow([stamp, f"RECOVERED_{cid:X}", f"{name} returned to range", "Clear range fault"])
                            f.flush()

                for cid, (name, timeout) in watched.items():
                    if now - last_seen.get(cid, now) > timeout:
                        fault_key = f"TIMEOUT_{cid:X}"
                        if fault_key not in active_faults:
                            active_faults.add(fault_key)
                            stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
                            detail = f"{name} message timeout"
                            print(f"WARNING: {detail}")
                            writer.writerow([stamp, fault_key, detail, "Controller enters safe state"])
                            f.flush()
                    else:
                        fault_key = f"TIMEOUT_{cid:X}"
                        if fault_key in active_faults:
                            active_faults.remove(fault_key)
                            stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
                            writer.writerow([stamp, f"RECOVERED_{cid:X}", f"{name} communication restored", "Clear timeout"])
                            f.flush()

                bus.send(can.Message(arbitration_id=ID_DIAGNOSTIC_HEARTBEAT, data=bytes([len(active_faults) & 0xFF]), is_extended_id=False))
    except KeyboardInterrupt:
        print("\nDiagnostic ECU stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
