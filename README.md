# Automotive Communication Networks — SocketCAN Assignments

This package contains three independent SocketCAN projects:

- `1/` — Exploring SocketCAN: Vehicle ECU, Dashboard ECU, Logger ECU, filters, watchdog, unknown frames and CAN FD.
- `2/` — Distributed system: Smart Greenhouse with Sensor, Controller, Actuator and Diagnostic ECUs.
- `3/` — AI-assisted DBC workflow: DBC database, transmitter, decoded dashboard and validation utility.

All projects use Python 3, `python-can` and Linux SocketCAN. Assignment 3 additionally uses `cantools`.

## Important: WSL2 kernel requirement

These projects use the Linux SocketCAN API. The `vcan` interface is a Linux kernel feature. Your current WSL2 kernel previously reported that `vcan` was unavailable:

`modprobe: FATAL: Module vcan not found`

Until `CONFIG_CAN`, `CONFIG_CAN_RAW` and `CONFIG_CAN_VCAN` are enabled in the WSL2 kernel (built in or as modules), the commands that create `vcan0` will fail. Installing Python packages cannot add a missing kernel driver.

Use a Linux kernel with SocketCAN and vcan support. Options include:
1. Build/use a WSL2 kernel with CAN, CAN_RAW and CAN_VCAN enabled.
2. Run the projects on native Ubuntu.
3. Use an Ubuntu VM whose kernel includes SocketCAN/vcan.

Do not start the Python ECUs until `ip link show vcan0` succeeds.

## Common setup

On Ubuntu:

```bash
sudo apt update
sudo apt install -y can-utils iproute2 python3-venv
```

Create and activate a virtual environment inside the assignment folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install that assignment's dependencies:

```bash
pip install -r requirements.txt
```

Create the virtual CAN interface:

```bash
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan
sudo ip link set dev vcan0 up
```

For CAN FD demonstrations, set the CAN FD MTU:

```bash
sudo ip link set dev vcan0 down
sudo ip link set dev vcan0 mtu 72
sudo ip link set dev vcan0 up
```

If `vcan0` already exists, do not add it again. Bring it up with `sudo ip link set vcan0 up`.

Open separate terminals in the relevant assignment folder. Activate its `.venv` in each terminal before running its Python program.

## General SocketCAN observation commands

```bash
ip -details link show vcan0
ip -s link show vcan0
candump vcan0
```

Inject a standard CAN frame manually:

```bash
cansend vcan0 100#028F
```

Stop an application with `Ctrl+C`.

## Scope and limitations

`vcan` validates application-level message exchange, SocketCAN sockets, filters, encoding/decoding, logging and multi-process integration. It does not reproduce physical-layer signalling, termination, electrical noise, real bus arbitration timing, ACK/error behaviour, transceiver faults or real CAN FD data-phase timing. Those require physical CAN hardware.
