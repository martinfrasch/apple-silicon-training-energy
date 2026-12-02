#!/usr/bin/env python3
"""Sudo-free die-temperature readout on Apple silicon via the IOHIDEventSystem temperature sensors (the same private
interface used by menu-bar monitors). No root, no installs. Returns {sensor name: deg C}; names are the HID 'Product'
strings (e.g. PMU tdie*, PMU tdev*). Undocumented Apple interface: verify sensor names on each macOS update.
  python3 scripts/mac_temps.py   -> prints the current readings
"""
import ctypes, ctypes.util

_cf = ctypes.CDLL(ctypes.util.find_library('CoreFoundation'))
_io = ctypes.CDLL(ctypes.util.find_library('IOKit'))
V = ctypes.c_void_p
for f, res, args in [
        (_cf.CFStringCreateWithCString, V, [V, ctypes.c_char_p, ctypes.c_uint32]),
        (_cf.CFNumberCreate, V, [V, ctypes.c_int, V]),
        (_cf.CFDictionaryCreate, V, [V, V, V, ctypes.c_long, V, V]),
        (_cf.CFArrayGetCount, ctypes.c_long, [V]), (_cf.CFArrayGetValueAtIndex, V, [V, ctypes.c_long]),
        (_cf.CFStringGetCString, ctypes.c_bool, [V, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]),
        (_cf.CFRelease, None, [V]),
        (_io.IOHIDEventSystemClientCreate, V, [V]), (_io.IOHIDEventSystemClientSetMatching, ctypes.c_int, [V, V]),
        (_io.IOHIDEventSystemClientCopyServices, V, [V]),
        (_io.IOHIDServiceClientCopyProperty, V, [V, V]),
        (_io.IOHIDServiceClientCopyEvent, V, [V, ctypes.c_int64, ctypes.c_int32, ctypes.c_int64]),
        (_io.IOHIDEventGetFloatValue, ctypes.c_double, [V, ctypes.c_int32])]:
    f.restype, f.argtypes = res, args
UTF8, SINT32, TEMP = 0x08000100, 3, 15


def _s(txt):
    return _cf.CFStringCreateWithCString(None, txt.encode(), UTF8)


def _client():
    page, usage = ctypes.c_int32(0xff00), ctypes.c_int32(5)   # Apple vendor page, temperature-sensor usage
    keys = (V * 2)(_s('PrimaryUsagePage'), _s('PrimaryUsage'))
    vals = (V * 2)(_cf.CFNumberCreate(None, SINT32, ctypes.byref(page)), _cf.CFNumberCreate(None, SINT32, ctypes.byref(usage)))
    cb_k = V.in_dll(_cf, 'kCFTypeDictionaryKeyCallBacks'); cb_v = V.in_dll(_cf, 'kCFTypeDictionaryValueCallBacks')
    match = _cf.CFDictionaryCreate(None, keys, vals, 2, ctypes.addressof(cb_k), ctypes.addressof(cb_v))
    c = _io.IOHIDEventSystemClientCreate(None); _io.IOHIDEventSystemClientSetMatching(c, match)
    return c


_C, _PRODUCT = None, None


def read():
    global _C, _PRODUCT
    if _C is None:
        _C, _PRODUCT = _client(), _s('Product')
    svcs = _io.IOHIDEventSystemClientCopyServices(_C); out = {}
    if not svcs:
        return out
    buf = ctypes.create_string_buffer(256)
    for i in range(_cf.CFArrayGetCount(svcs)):
        sv = _cf.CFArrayGetValueAtIndex(svcs, i)
        name = _io.IOHIDServiceClientCopyProperty(sv, _PRODUCT)
        ev = _io.IOHIDServiceClientCopyEvent(sv, TEMP, 0, 0)
        if name and ev and _cf.CFStringGetCString(name, buf, 256, UTF8):
            t = _io.IOHIDEventGetFloatValue(ev, TEMP << 16)
            key = buf.value.decode(); k, j = key, 1
            while k in out:   # duplicate sensor names exist; keep all
                j += 1; k = f'{key}#{j}'
            out[k] = round(t, 2)
        if ev:
            _cf.CFRelease(ev)
        if name:
            _cf.CFRelease(name)
    _cf.CFRelease(svcs)
    return out


def dies(r):
    return {k: v for k, v in r.items() if k.startswith('PMU tdie')}


if __name__ == '__main__':
    r = read(); d = dies(r)
    assert d and all(0 < v < 130 for v in d.values()), f'no plausible die sensors: {r}'   # some tdev channels read ~-22 (unused)
    print(f'{len(d)} die sensors: mean {sum(d.values()) / len(d):.2f}, max {max(d.values()):.2f} C')
