#!/usr/bin/env python3
"""Analyze raw getevent -lt captures of honor,ts_pen (no root needed)."""
import re
import sys
from collections import Counter, defaultdict

LINE = re.compile(
    r"^\s*\[\s*([\d.]+)\]\s+(EV_\w+)\s+(\S+)\s+(\S+)\s*$"
)

def s32(v):
    return v - 0x100000000 if v >= 0x80000000 else v

def parse(path):
    frames, cur = [], {}
    keystate = {}
    counts = Counter()
    values = defaultdict(list)
    keys = defaultdict(lambda: Counter())
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = LINE.match(line.strip())
            if not m:
                continue
            t, ev, code, val = m.groups()
            t = float(t)
            counts[(ev, code)] += 1
            if ev == "EV_ABS":
                try:
                    n = s32(int(val, 16))
                except ValueError:
                    continue
                cur[code] = n
                values[code].append(n)
            elif ev == "EV_KEY":
                keys[code][val] += 1
                keystate[code] = val
            elif ev == "EV_SYN" and code == "SYN_REPORT":
                snap = dict(keystate)
                snap.update(cur)
                snap["_t"] = t
                frames.append(snap)
                cur = {}
    return frames, counts, values, keys

def show(path):
    frames, counts, values, keys = parse(path)
    print("=" * 72)
    print("FILE:", path)
    print("frames:", len(frames),
          "t:", f"{frames[0]['_t']:.3f}..{frames[-1]['_t']:.3f}" if frames else "n/a")
    print("-- event counts --")
    for (ev, code), n in counts.most_common():
        print(f"  {ev:8s} {code:20s} {n}")
    print("-- key transitions --")
    for code, c in keys.items():
        print(f"  {code:20s} {dict(c)}")
    print("-- abs value ranges --")
    for code, vals in sorted(values.items()):
        print(f"  {code:20s} min={min(vals):7d} max={max(vals):7d} "
              f"uniq={len(set(vals)):5d} last={vals[-1]}")
    # Segment by pen state (hover vs touch) using frame state
    states = []
    for fr in frames:
        digi = fr.get("BTN_DIGI")
        touch = fr.get("BTN_TOUCH")
        if touch == "DOWN":
            st = "CONTACT"
        elif digi == "DOWN":
            st = "HOVER"
        else:
            st = "OUT/EMPTY"
        states.append((fr["_t"], st, fr))
    segs = []
    for t, st, fr in states:
        if not segs or segs[-1][0] != st:
            segs.append([st, t, t, [fr]])
        else:
            segs[-1][2] = t
            segs[-1][3].append(fr)
    print("-- state segments --")
    for st, t0, t1, fs in segs:
        press = [x["ABS_PRESSURE"] for x in fs if "ABS_PRESSURE" in x]
        dist = [x["001d"] for x in fs if "001d" in x]
        tiltx = [x["ABS_TILT_X"] for x in fs if "ABS_TILT_X" in x]
        tilty = [x["ABS_TILT_Y"] for x in fs if "ABS_TILT_Y" in x]
        print(f"  {st:10s} {t0:9.3f}..{t1:9.3f} ({t1-t0:5.2f}s, {len(fs):4d} frames)"
              f" P={f'{min(press)}..{max(press)}' if press else '-':>12s}"
              f" D={f'{min(dist)}..{max(dist)}' if dist else '-':>14s}"
              f" TX={f'{min(tiltx)}..{max(tiltx)}' if tiltx else '-':>10s}"
              f" TY={f'{min(tilty)}..{max(tilty)}' if tilty else '-':>10s}")
    # Pressure histogram (binned)
    if values.get("ABS_PRESSURE"):
        p = values["ABS_PRESSURE"]
        bins = Counter((v // 256) * 256 for v in p)
        print("-- pressure histogram (256-wide bins) --")
        for b in sorted(bins):
            print(f"  {b:5d}..{b+255:5d}: {bins[b]}")

if __name__ == "__main__":
    for arg in sys.argv[1:]:
        show(arg)
