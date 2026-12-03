# Assignment 1 — Exploring SocketCAN

## Objective

Create a software-only vehicle CAN network with a Vehicle ECU, Dashboard ECU and Logger ECU using Linux SocketCAN and `vcan0`.

## Project files

- `vehicle_ecu.py`: generates speed, RPM and coolant temperature; optional unknown and CAN FD frames.
- `dashboard_ecu.py`: decodes signals, supports `all`, `speed` and `rpm` SocketCAN filters, and detects missing speed messages.
- `logger_ecu.py`: records all visible CAN traffic to `logs/can_log.csv`.
- `can_config.py`: shared identifiers and signal encoding/decoding.

## Setup

```bash
sudo apt update
sudo apt install -y can-utils iproute2 python3-venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan
sudo ip link set dev vcan0 up
```

For CAN FD:

```bash
sudo ip link set vcan0 down
sudo ip link set vcan0 mtu 72
sudo ip link set vcan0 up
```

## Run

Use separate terminals in this folder and activate `.venv` in each terminal.

```bash
python3 vehicle_ecu.py
python3 dashboard_ecu.py
python3 logger_ecu.py
candump vcan0
```

## Challenge commands

```bash
python3 dashboard_ecu.py --filter all
python3 dashboard_ecu.py --filter speed
python3 dashboard_ecu.py --filter rpm
python3 vehicle_ecu.py --unknown
python3 vehicle_ecu.py --rate 1
python3 vehicle_ecu.py --rate 10
python3 vehicle_ecu.py --rate 50
python3 vehicle_ecu.py --rate 100
python3 dashboard_ecu.py --timeout 5
python3 vehicle_ecu.py --fd
tail -f logs/can_log.csv
```

Run only one Vehicle ECU at a time. Stop it with Ctrl+C before changing its options.

## CAN message definitions

All identifiers are standard 11-bit IDs.

| Signal | CAN ID | DLC | Encoding | Range |
|---|---:|---:|---|---|
| Vehicle speed | 0x100 | 2 | unsigned big-endian, raw = km/h × 10 | 0–120 km/h |
| Engine RPM | 0x101 | 2 | unsigned big-endian, 1 count/RPM | 800–5000 rpm |
| Coolant temperature | 0x102 | 1 | unsigned byte, 1 °C/count | 20–120 °C |
| Unknown test | 0x200 | 4 | `12 34 56 78` | Test frame |
| CAN FD test | 0x500 | 16 | bytes `00` through `0F` | Test frame |

## Investigation notes

SocketCAN exposes CAN controllers and virtual CAN devices through Linux's networking stack. Applications use `AF_CAN` raw sockets, and `python-can` provides a Python interface to those sockets. Multiple applications can bind independent receive sockets to the same interface and observe matching frames simultaneously.

The dashboard uses kernel/socket CAN filters. The logger receives raw frames and does not need a signal database. The speed watchdog detects absence of the speed frame after a configurable timeout.

Classical CAN carries up to 8 data bytes. CAN FD carries up to 64 data bytes and optionally supports a faster data phase. The provided virtual CAN test sends a 16-byte FD frame. `vcan` does not reproduce real physical bit timing or the CAN FD bitrate advantage.

## Expected challenge observations

1. Traffic observation: dashboard, logger and `candump` can receive the same matching frames independently. Enabling the logger does not consume frames from the dashboard.
2. Filtering: `all` receives all identifiers; `speed` receives only 0x100; `rpm` receives only 0x101.
3. Unknown message: ID 0x200 is logged as raw traffic and identified by the dashboard as unknown; the other messages continue.
4. Rate study: each cycle sends three standard frames. At 1, 10, 50 and 100 cycles/s, the nominal vehicle message rates are 3, 30, 150 and 300 frames/s. Measure actual CPU and file growth on the target machine.
5. Node failure: after stopping the Vehicle ECU, the dashboard watchdog warns after the timeout. The logger remains alive but has no new vehicle frames to record.
6. CAN FD: the 16-byte ID 0x500 frame is received and logged as CAN FD.
7. Diagnostics: the watchdog supervises the periodic speed message. It is application-level supervision, not a CAN protocol error detector.

## Important limitations

`vcan` tests software networking and application logic. It does not simulate physical bus arbitration timing, electrical faults, termination, ACK/error signalling, transceiver behaviour or real CAN FD data-phase timing.
