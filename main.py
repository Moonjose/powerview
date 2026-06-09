import time
from pydualsense import pydualsense
from hidpp import open_interface, call, get_feature_index, voltage_to_percent

def read_dualsense():
    ds = pydualsense()
    try:
        ds.init()
        time.sleep(1)
        return ds.battery.Level, ds.battery.State != 0, None
    except Exception:
        return None
    finally:
        try:
            ds.close()
        except Exception:
            pass


def read_logitech(vid, pid, page, usage, device_idx, feature_id):
    dev = open_interface(vid, pid, page, usage)
    if dev is None:
        return None
    try:
        idx = get_feature_index(dev, device_idx, feature_id)
        if idx is None:
            return None
        resp = call(dev, device_idx, idx, 0)
        if not resp:
            return None
        mv = (resp[4] << 8) | resp[5]
        return voltage_to_percent(mv), bool(resp[6] & 0x80), mv
    finally:
        dev.close()


# (vid, pid, page, usage, device_idx, battery_feature_id)
G703 = (0x046D, 0xC539, 0xFF00, 0x0002, 0x01, 0x1001)
G733 = (0x046D, 0x0AFE, 0xFF43, 0x0202, 0xFF, 0x1F20)

# Returns: (pct, charging, mv_or_None) or None
results = [
    ("DualSense", read_dualsense()),
    ("G703",      read_logitech(*G703)),
    ("G733",      read_logitech(*G733)),
]

for name, r in results:
    if r is None:
        print(f"{name}: Unavailable")
        continue
    pct, charging, mv = r
    mv_str = f" ({mv}mV)" if mv else ""
    print(f"{name}: {pct}%{mv_str}{'  charging' if charging else ''}")