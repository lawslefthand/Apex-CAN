import cantools

DBC_PATH = "vehicle.dbc"

def main():
    database = cantools.database.load_file(DBC_PATH)
    print(f"Loaded DBC: {DBC_PATH}")
    for message in database.messages:
        print(f"Message {message.name}: ID=0x{message.frame_id:X}, DLC={message.length}")
        for signal in message.signals:
            print(
                f"  {signal.name}: start={signal.start}, length={signal.length}, "
                f"byte_order={signal.byte_order}, signed={signal.is_signed}, "
                f"factor={signal.scale}, offset={signal.offset}, "
                f"range=[{signal.minimum}, {signal.maximum}], unit={signal.unit}"
            )

    sample = {
        "VehicleSpeed": 65.5,
        "EngineRPM": 2450,
        "CoolantTemperature": 88,
        "FuelLevel": 72,
        "BatteryVoltage": 12.5
    }
    message = database.get_message_by_name("VehicleData")
    encoded = message.encode(sample)
    decoded = message.decode(encoded)
    print("\nSample engineering values:")
    print(sample)
    print(f"\nEncoded payload: {encoded.hex(' ').upper()}")
    print("\nDecoded values:")
    print(decoded)

    for key, expected in sample.items():
        actual = decoded[key]
        if abs(actual - expected) > 0.051:
            raise SystemExit(f"Validation failed for {key}: expected {expected}, got {actual}")
    print("\nDBC encode/decode validation PASSED")

if __name__ == "__main__":
    main()
