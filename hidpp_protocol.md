# HID++ 2.0 Long Report

Report `0x11`, always 20 bytes. The two examples below are this same format, only the values change.

## The format

```
[0] 0x11                     report id (long report)
[1] device_idx               which device
[2] feature_idx              LOCAL index of the feature
[3] (function << 4) | sw_id  function (high nibble) + sw_id (low nibble)
                              e.g. function=0, sw_id=9 -> (0 << 4) | 0x09 = 0x09
                              e.g. function=1, sw_id=9 -> (1 << 4) | 0x09 = 0x19
[4..19] params / payload     rest, padded with 0x00 up to 20 bytes
```

## ROOT getFeature (idx 0x00, function 0) — looks up feature 0x1001

**Request:**
```
[0] 0x11
[1] device_idx
[2] 0x00        Root (always 0)
[3] 0x09        function 0 (getFeature), sw_id 9 -> (0 << 4) | 0x09 = 0x09   
[4] 0x10        feature id high byte -> (0x1001 >> 8) & 0xFF = 0x10
[5] 0x01        feature id low byte -> 0x1001 & 0xFF = 0x01
[6..19] 0x00
```

**Response:**
```
[0] 0x11
[1] device_idx
[2] 0x00
[3] 0x09
[4] local_idx   local index (0x00 = not supported)
[5] type        flags
[6] version
[7..19] 0x00
```

## battery getBatteryVoltage (idx from the step above, e.g. 0x06, function 0)

**Request:**
```
[0] 0x11
[1] device_idx
[2] 0x06        local index of 0x1001
[3] 0x09        function 0 (getBatteryVoltage), sw_id 9 -> (0 << 4) | 0x09 = 0x09   
[4..19] 0x00
```

**Response:**
```
[0] 0x11
[1] device_idx
[2] 0x06
[3] 0x09
[4] volt_hi     voltage high byte
[5] volt_lo     voltage low byte
                mv = (volt_hi << 8) | volt_lo
                e.g. volt_hi=0x0F, volt_lo=0xA0 → (0x0F << 8) | 0xA0 = 4000 mV
[6] flags       charging status, external power, etc
[7..19] 0x00
```