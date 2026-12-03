import csv
import os
from datetime import datetime, timezone
import can

from can_config import CAN_INTERFACE

def main():
    os.makedirs("logs", exist_ok=True)
    filename = "logs/can_log.csv"
    bus = can.Bus(interface="socketcan", channel=CAN_INTERFACE, fd=True)
    print(f"Logger ECU online; writing {filename}")

    try:
        with open(filename, "a", newline="", encoding="utf-8") as output:
            writer = csv.writer(output)
            if os.path.getsize(filename) == 0:
                writer.writerow(["Timestamp_UTC", "CAN_ID", "DLC", "Payload", "Frame_Type", "Identifier_Type"])
            output.flush()
            while True:
                msg = bus.recv(timeout=1)
                if msg is None:
                    continue
                timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
                frame_type = "CAN FD" if msg.is_fd else "Classical CAN"
                identifier_type = "Extended" if msg.is_extended_id else "Standard"
                writer.writerow([timestamp, f"0x{msg.arbitration_id:X}", msg.dlc, msg.data.hex(" ").upper(), frame_type, identifier_type])
                output.flush()
                print(f"{timestamp} ID=0x{msg.arbitration_id:X} DLC={msg.dlc} DATA={msg.data.hex(' ').upper()} {frame_type}")
    except KeyboardInterrupt:
        print("\nLogger ECU stopped")
    finally:
        bus.shutdown()

if __name__ == "__main__":
    main()
