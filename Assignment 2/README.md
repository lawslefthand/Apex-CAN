# Assignment 2 — Distributed SocketCAN System: Smart Greenhouse

## Selected application

A smart greenhouse monitors air temperature, relative humidity, soil moisture and ambient light. A controller computes fan, pump and grow-light commands. An actuator ECU applies the commands in software, while a dedicated Diagnostic ECU monitors sensor message freshness and signal ranges.

## ECU responsibilities

| ECU | Responsibility | Transmits | Receives |
|---|---|---|---|
| Sensor ECU | Simulates four sensors | 0x100–0x103 | Actuator status 0x300 |
| Controller ECU | Control logic and HMI | 0x200–0x203 | 0x100–0x103 and 0x300 |
| Actuator ECU | Applies commands in simulated outputs | 0x300 | 0x200–0x203 |
| Diagnostic ECU | Detects missing/invalid sensor messages and logs faults | 0x401 | 0x100–0x103 |

## Architecture

```text
              Sensor ECU
       Temp / RH / Soil / Light
                  |
                  | 0x100–0x103
                  v
          SocketCAN / vcan0
             /          \
            v            v
      Controller ECU  Diagnostic ECU
        |     ^          |
 0x200–203    | 0x300    | 0x401 heartbeat
        v     |          v
           Actuator ECU
         Fan / Pump / Light
```

## CAN matrix

All messages use standard 11-bit identifiers.

| CAN ID | Transmitter | Receiver(s) | Signal | Type | Rate |
|---:|---|---|---|---|---|
| 0x100 | Sensor | Controller, Diagnostic | Air temperature, signed int16, 0.1 °C/bit | Periodic | 1 Hz |
| 0x101 | Sensor | Controller, Diagnostic | Humidity, signed int16, 0.1 %/bit | Periodic | 1 Hz |
| 0x102 | Sensor | Controller, Diagnostic | Soil moisture, uint8, 1 %/bit | Periodic | 1 Hz |
| 0x103 | Sensor | Controller, Diagnostic | Light level, uint8, 1 %/bit | Periodic | 1 Hz |
| 0x200 | Controller | Actuator | Fan command, uint8, 0=OFF/1=ON | Event-triggered | On change |
| 0x201 | Controller | Actuator | Pump command, uint8, 0=OFF/1=ON | Event-triggered | On change |
| 0x202 | Controller | Actuator | Grow-light command, uint8, 0=OFF/1=ON | Event-triggered | On change |
| 0x203 | Controller | Actuator | Alarm command, uint8, 0=CLEAR/1=ACTIVE | Event-triggered | On change |
| 0x300 | Actuator | Controller, Sensor | Fan, pump, grow light, alarm state; four uint8 values | Periodic | 1 Hz |
| 0x401 | Diagnostic | Network | Active fault count | Periodic heartbeat | ~5 Hz |

ID 0x400 is reserved for a future detailed diagnostic event frame. The event details are stored in the diagnostic CSV log.

## Control policy

- Fan turns ON when air temperature exceeds 29 °C.
- Pump turns ON when soil moisture falls below 40%.
- Grow light turns ON when ambient light is below 35%.
- Alarm activates for invalid sensor values or stale sensor data.
- The Diagnostic ECU independently detects sensor timeouts and invalid values.

## Signal definitions

| Signal | Encoding | Range / validity |
|---|---|---|
| Air temperature | Signed 16-bit big-endian, raw × 0.1 °C | 0–60 °C |
| Relative humidity | Signed 16-bit big-endian, raw × 0.1 % | 0–100 % |
| Soil moisture | Unsigned 8-bit, 1 %/bit | 0–100 % |
| Light level | Unsigned 8-bit, 1 %/bit | 0–100 % |
| Actuator commands | One byte, 0 or 1 | Discrete state |

## Setup

Use the common setup in the root README. Install dependencies from this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create and bring up `vcan0` as described in the root README.

## Run all four ECUs

Open four terminals in this folder. Activate `.venv` in each.

```bash
python3 sensor_ecu.py
python3 controller_ecu.py
python3 actuator_ecu.py
python3 diagnostic_ecu.py
```

Observe the bus in another terminal:

```bash
candump vcan0
```

## Verification challenges

### Normal operation

Run all four ECUs. Observe periodic sensor traffic, controller command frames, actuator status and diagnostic heartbeat.

### Missing message / node failure

Stop the Sensor ECU with Ctrl+C. The Diagnostic ECU should report sensor message timeouts after approximately three seconds. The Controller ECU also raises its alarm command when sensor data becomes stale.

Restart the Sensor ECU. The Diagnostic ECU records recovery when messages resume.

### Sensor fault injection

Stop the normal Sensor ECU and run:

```bash
python3 sensor_ecu.py --bad-temp
```

The Diagnostic ECU should report an out-of-range temperature. The controller activates the alarm command.

For invalid humidity:

```bash
python3 sensor_ecu.py --bad-humidity
```

Only run one Sensor ECU at a time.

### Recovery

Stop the fault-injected Sensor ECU and restart normally:

```bash
python3 sensor_ecu.py
```

The diagnostic log records the return to valid range and communication recovery.

### Fault/event log

```bash
tail -f logs/diagnostic_events.csv
```

### Message rate

The sensor ECU supports a configurable rate:

```bash
python3 sensor_ecu.py --rate 2
python3 sensor_ecu.py --rate 5
```

## HMI

The Controller ECU presents current sensor values and calculated actuator states in its terminal. The Actuator ECU prints received state changes. The Diagnostic ECU prints faults and maintains `logs/diagnostic_events.csv`.

## Test case summary

| Test | Stimulus | Expected result |
|---|---|---|
| FT-01 | Run all ECUs | Sensor values and actuator states update |
| FT-02 | Temperature >29 °C | Fan command ON |
| FT-03 | Soil moisture <40% | Pump command ON |
| FT-04 | Light <35% | Grow-light command ON |
| FT-05 | Stop Sensor ECU | Timeout faults and controller alarm |
| FT-06 | Inject 200 °C | Range fault recorded |
| FT-07 | Restart normal Sensor ECU | Recovery recorded |
| IT-01 | Observe with `candump` | All ECU message IDs visible |

## Engineering limitations

This is a software simulation. Sensor values and actuators are simulated; there are no physical sensors, relays, pumps or fans. `vcan` does not model real CAN bus timing or electrical faults. The diagnostic ECU's timeout and range checks are application-level mechanisms.
