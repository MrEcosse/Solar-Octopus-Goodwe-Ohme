#!/usr/bin/env python3
"""Set the charge window on a GoodWe ES/BP inverter (e.g. GW5000S-BP) locally.

Sends the same AA55 commands SolarGo uses (captured 7 Dec 2026):
  032c  charge window   start h, start m, end h, end m, charge power %
  032d  discharge window start h, start m, end h, end m, discharge power limit %
  0359  work mode (03 = Eco)
  031d  apply
Whichever window isn't being changed is read first and written back unchanged.
Note: the discharge window's power % is also the inverter's discharge power limit
(SolarGo shows it as "Discharge Power Limit"), so clear-discharge keeps it.

Usage:
  goodwe_slot.py --host 192.168.147.55 status
  goodwe_slot.py --host 192.168.147.55 charge 23:30 05:30 70
  goodwe_slot.py --host 192.168.147.55 charge-clear      (charge window 00:00-00:00)
  goodwe_slot.py --host 192.168.147.55 discharge 16:00 19:00 50
                                     (forced discharge window + power %, e.g. to export)
  goodwe_slot.py --host 192.168.147.55 discharge-clear   (discharge window 00:00-00:00)
  (older names still work: set = charge, clear = charge-clear,
   clear-discharge = discharge-clear)
  add --dry-run to print the frames without sending them.
Prints one line of JSON (usable as a shell_command response in Home Assistant).
No third-party packages needed.
"""
import argparse
import json
import socket
import time
import sys

PORT = 8899
HEADER = bytes.fromhex("aa55c07f")


def frame(ctrl: int, func: int, payload: bytes = b"") -> bytes:
    body = HEADER + bytes([ctrl, func, len(payload)]) + payload
    return body + (sum(body) & 0xFFFF).to_bytes(2, "big")


def valid(resp: bytes) -> bool:
    return (
        len(resp) >= 9
        and resp[:4] == bytes.fromhex("aa557fc0")
        and sum(resp[:-2]) & 0xFFFF == int.from_bytes(resp[-2:], "big")
    )


def send(host: str, data: bytes, ctrl: int, func: int, retries: int = 6) -> bytes:
    # The inverter also answers Home Assistant's own polling on this port and can be
    # slow or busy for a few seconds: retry with a longer wait (up to ~20 s per frame,
    # keeping a whole run well inside shell_command's 60 s limit).
    want = (ctrl, func | 0x80)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(3)
        for attempt in range(retries):
            if attempt:
                time.sleep(0.5)
            s.sendto(data, (host, PORT))
            try:
                while True:
                    resp, _ = s.recvfrom(1024)
                    if valid(resp) and (resp[4], resp[5]) == want:
                        return resp
            except socket.timeout:
                continue
    raise RuntimeError(f"no valid reply to {data.hex()}")


def write(host: str, func: int, payload: bytes) -> None:
    resp = send(host, frame(0x03, func, payload), 0x03, func)
    if resp[7:8] != b"\x06":
        raise RuntimeError(f"inverter refused {func:02x}: {resp.hex()}")


def read_windows(host: str) -> dict:
    p = send(host, frame(0x01, 0x09), 0x01, 0x09)[7:-2]
    return {
        "charge_start": f"{p[0]:02d}:{p[1]:02d}",
        "charge_end": f"{p[2]:02d}:{p[3]:02d}",
        "charge_power": int.from_bytes(p[4:6], "big"),
        "discharge_start": f"{p[6]:02d}:{p[7]:02d}",
        "discharge_end": f"{p[8]:02d}:{p[9]:02d}",
        "discharge_power": int.from_bytes(p[10:12], "big"),
    }


def hm(text: str) -> tuple:
    h, m = (int(x) for x in text.split(":"))
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(f"bad time {text}")
    return h, m


def hm_of(text: str) -> bytes:
    return bytes(hm(text))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--dry-run", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    for name, alias in (("charge", "set"), ("discharge", None)):
        sp = sub.add_parser(name, aliases=[alias] if alias else [])
        sp.add_argument("start")
        sp.add_argument("end")
        sp.add_argument("power", type=int)
    sub.add_parser("charge-clear", aliases=["clear"])
    sub.add_parser("discharge-clear", aliases=["clear-discharge"])
    a = ap.parse_args()
    a.cmd = {"set": "charge", "clear": "charge-clear",
             "clear-discharge": "discharge-clear"}.get(a.cmd, a.cmd)

    try:
        before = read_windows(a.host) if not a.dry_run else {
            "charge_start": "23:30", "charge_end": "05:30", "charge_power": 70,
            "discharge_start": "00:00", "discharge_end": "00:00", "discharge_power": 70}
        if a.cmd == "status":
            print(json.dumps({"ok": True, **before}))
            return 0
        if a.cmd in ("charge", "discharge") and not 0 <= a.power <= 100:
            raise ValueError("power must be 0-100")
        charge = (hm_of(before.get("charge_start", "00:00")) + hm_of(before.get("charge_end", "00:00"))
                  + bytes([before.get("charge_power", 0) & 0xFF]))
        discharge = (hm_of(before["discharge_start"]) + hm_of(before["discharge_end"])
                     + bytes([before["discharge_power"] & 0xFF]))
        if a.cmd == "charge":
            charge = hm_of(a.start) + hm_of(a.end) + bytes([a.power])
        elif a.cmd == "charge-clear":  # keep the power value, zero the times
            charge = bytes(4) + charge[4:]
        elif a.cmd == "discharge":
            discharge = hm_of(a.start) + hm_of(a.end) + bytes([a.power])
        else:  # discharge-clear: keep the power (it is also the discharge power limit)
            discharge = bytes(4) + discharge[4:]
        steps = [(0x2C, charge), (0x2D, discharge), (0x59, b"\x03"), (0x1D, b"")]
        if not a.dry_run and (charge, discharge) == (
                hm_of(before["charge_start"]) + hm_of(before["charge_end"])
                + bytes([before["charge_power"] & 0xFF]),
                hm_of(before["discharge_start"]) + hm_of(before["discharge_end"])
                + bytes([before["discharge_power"] & 0xFF])):
            # already set: skip the writes (each save restarts the inverter's control for ~1 min)
            print(json.dumps({"ok": True, "unchanged": True, "after": before}))
            return 0
        if a.dry_run:
            print(json.dumps({"ok": True, "dry_run": True,
                              "frames": [frame(0x03, f, p).hex() for f, p in steps]}))
            return 0
        for func, payload in steps:
            write(a.host, func, payload)
        after = read_windows(a.host)
        print(json.dumps({"ok": True, "before": before, "after": after}))
        return 0
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
