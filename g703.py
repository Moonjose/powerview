import hid
import time

# Find the correct HID Interface ------------------------------------
VID_LOGITECH = 0x046D
PID_LIGHTSPEED = 0xC539

devices = hid.enumerate(VID_LOGITECH, PID_LIGHTSPEED)
print(f"Found {len(devices)} interfaces on the Logitech dongle")

LABELS = {
    (0x0001, 0x0002): "standard mouse",
    (0x0001, 0x0006): "standard keyboard",
    (0x0001, 0x0080): "system control (power, sleep)",
    (0x000C, 0x0001): "media control (volume, play/pause)",
    (0xFF00, 0x0001): "HID++ short reports (vendor)",
    (0xFF00, 0x0002): "HID++ long reports (vendor)",
    (0xFF00, 0x0004): "other vendor interface",
}

for i, d in enumerate(devices):
    page = d['usage_page']
    usage = d['usage']
    label = LABELS.get((page, usage), "unknown")
    print(f"  [{i}] page=0x{page:04X} usage=0x{usage:04X}  ->  {label}")

PAGE_HIDPP = 0xFF00
USAGE_LONG = 0x0002

target = None
for d in devices:
    if d['usage_page'] == PAGE_HIDPP and d['usage'] == USAGE_LONG:
        target = d
        break

if target is None:
    print("Could not find HID++ long report interface!")
    exit(1)

print(f"\nSelected interface:")
print(f"  page=0x{target['usage_page']:04X} usage=0x{target['usage']:04X}")
print(f"  path={target['path']}")

# Open the correct Path using the interface ------------------------------------

dev = hid.device()
dev.open_path(target['path'])

# Ping to check the comunication ------------------------------------

print(f"\nChannel open!")
print(f"  Manufacturer: {dev.get_manufacturer_string()}")
print(f"  Product:      {dev.get_product_string()}")

DEVICE_IDX = 0x01
ROOT_FEATURE = 0x00
PING_FUNCTION = 0x01
SW_ID = 0x09

byte3 = (PING_FUNCTION << 4) | SW_ID

request = [0x11, DEVICE_IDX, ROOT_FEATURE, byte3, 0x00, 0x00, 0x5A]
request += [0x00] * (20 - len(request))

print(f"\nSending ping:")
print(f"{' '.join(f'{b:02X}' for b in request[:8])}...")

dev.write(request)

response = None
deadline = time.time() + 2

while time.time() < deadline:
    data = dev.read(20, timeout_ms=200)

    if not data or len(data) < 7:
        continue

    if (data[1] == DEVICE_IDX and data[2] == ROOT_FEATURE and data[3] == byte3):
        response = data
        break

    print(f" (ignoring: {' '.join(f'{b:02X}' for b in data[:8])})")

if response:
    print(f"\nValid response:")
    print(f"  {' '.join(f'{b:02X}' for b in response[:8])}")
    print(f"  HID++ version: {response[4]}.{response[5]}")
else:
    print(f"\nTimed out after 2s")

# Looking for the correct BATTERY_VOLTAGE feature ID ------------------------------------

BATTERY_VOLTAGE_ID = 0x1001 # 16 bits, it needs to be splitted into 2 bytes
GETFEATURE_FUNCTION = 0x00 

byte3_get = (GETFEATURE_FUNCTION << 4) | SW_ID # default Bit Packing for the byte 3

id_high = (BATTERY_VOLTAGE_ID >> 8) & 0xFF   # right shift & Mask -> 0x10
id_low  = BATTERY_VOLTAGE_ID & 0xFF          # lower position, mask only -> 0x01 

request_get = [0x11, DEVICE_IDX, ROOT_FEATURE, byte3_get, id_high, id_low] 
request_get += [0x00] * (20 - len(request_get)) 

print(f"\nAsking Root: 'what is the local index of BATTERY_VOLTAGE (0x1001)?'")
print(f"  request: {' '.join(f'{b:02X}' for b in request_get[:8])}")

dev.write(request_get)

response_get = None
deadline = time.time() + 2

while time.time() < deadline:
    data = dev.read(20, timeout_ms=200)
    if not data or len(data) < 7:
        continue
    if (data[1] == DEVICE_IDX and data[2] == ROOT_FEATURE and data[3] == byte3_get):
        response_get = data
        break

if response_get is None:
    print("Timeout — Root did not respond")
    dev.close()
    exit(1)

battery_feature_idx = response_get[4]

if battery_feature_idx == 0:
    print("BATTERY_VOLTAGE not supported by this device")
    dev.close()
    exit(1)

print(f"  response: {' '.join(f'{b:02X}' for b in response_get[:8])}")
print(f"  -> BATTERY_VOLTAGE is at local index {battery_feature_idx}")


# Reading the battery voltage ------------------------------------

READ_VOLTAGE_FUNCTION = 0x00
byte3_bat = (READ_VOLTAGE_FUNCTION << 4) | SW_ID

request_bat = [0x11, DEVICE_IDX, battery_feature_idx, byte3_bat]
request_bat += [0x00] * (20 - len(request_bat))

print(f"\nRequesting voltage (feature {battery_feature_idx}, function 0)...")
print(f"  request: {' '.join(f'{b:02X}' for b in request_bat[:8])}")

dev.write(request_bat)

response_bat = None
deadline = time.time() + 2

while time.time() < deadline:
    data = dev.read(20, timeout_ms=200)
    if not data or len(data) < 7:
        continue
    if (data[1] == DEVICE_IDX and data[2] == battery_feature_idx and data[3] == byte3_bat):
        response_bat = data
        break

if response_bat is None:
    print("Timeout — battery did not respond")
    dev.close()
    exit(1)

print(f"  response: {' '.join(f'{b:02X}' for b in response_bat[:8])}")

voltage_mv = (response_bat[4] << 8) | response_bat[5]

status = response_bat[6]
charging = bool(status & 0x80)

LIPO_CURVE = [
    (4200, 100), (4100, 90), (4020, 80), (3960, 70), (3895, 60),
    (3830, 50),  (3760, 40), (3695, 30), (3640, 20), (3590, 10),
    (3500, 0),
]

def voltage_to_percent(mv):
    if mv >= LIPO_CURVE[0][0]:
        return 100
    for i in range(1, len(LIPO_CURVE)):
        v, p = LIPO_CURVE[i]
        vp, pp = LIPO_CURVE[i-1]
        if mv >= v:
            return round(p + (pp - p) * (mv - v) / (vp - v))
    return 0

percent = voltage_to_percent(voltage_mv)

print(f"\n=== G703 Battery ===")
print(f"  Voltage:   {voltage_mv} mV")
print(f"  Estimate:  {percent}%")
print(f"  Charging:  {'yes' if charging else 'no'}")
print(f"  Raw status: 0x{status:02X}")

dev.close()
print(f"Channel closed.")