import hid
import time

def open_interface(vid, pid, usage_page, usage):
    target = next((d for d in hid.enumerate(vid, pid) if d['usage_page'] == usage_page and d['usage'] == usage), None)
            
    if target is None:
        return None
    dev = hid.device()
    try:
        dev.open_path(target['path'])
    except Exception:
        return None
    return dev


def call(dev, device_idx, feature_idx, function, params=None, sw_id=0x09):
    params = params or []

    # drain pending notifications (button events, etc.)
    dev.set_nonblocking(1)
    while dev.read(20, timeout_ms=20):
        pass

    byte3 = (function << 4) | sw_id
    req = [0x11, device_idx, feature_idx, byte3] + list(params)
    req += [0x00] * (20 - len(req))
    dev.write(req)

    dev.set_nonblocking(0)
    deadline = time.time() + 2
    while time.time() < deadline:
        data = dev.read(20, timeout_ms=200)
        if not data or len(data) < 7:
            continue
        # match expected response
        if data[1] == device_idx and data[2] == feature_idx and data[3] == byte3:
            return data
        # HID++ 2.0 error packet (byte 2 == 0xFF)
        if (data[1] == device_idx and data[2] == 0xFF
                and data[3] == feature_idx and data[4] == byte3):
            return None
    return None


def get_feature_index(dev, device_idx, feature_id):
    params = [(feature_id >> 8) & 0xFF, feature_id & 0xFF]
    resp = call(dev, device_idx, 0x00, 0x00, params) 
    return resp[4] if resp and resp[4] != 0 else None


def voltage_to_percent(mv):
    curve = [(4200,100),(4100,90),(4020,80),(3960,70),(3895,60),
             (3830,50),(3760,40),(3695,30),(3640,20),(3590,10),(3500,0)]
    if mv >= curve[0][0]:
        return 100
    for i in range(1, len(curve)):
        v, p = curve[i]; vp, pp = curve[i-1]
        if mv >= v:
            return round(p + (pp - p) * (mv - v) / (vp - v))
    return 0