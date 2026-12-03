CAN_INTERFACE = "vcan0"

ID_SPEED = 0x100
ID_RPM = 0x101
ID_TEMPERATURE = 0x102
ID_UNKNOWN = 0x200
ID_CAN_FD = 0x500

DEFAULT_RATE = 10.0

def encode_speed(speed_kmh):
    return round(speed_kmh * 10).to_bytes(2, "big")

def encode_rpm(rpm):
    return int(rpm).to_bytes(2, "big")

def encode_temperature(temp_c):
    return bytes([int(round(temp_c))])

def decode_speed(data):
    return int.from_bytes(data[:2], "big") / 10.0

def decode_rpm(data):
    return int.from_bytes(data[:2], "big")

def decode_temperature(data):
    return int(data[0])
