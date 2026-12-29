import datetime
import os
import subprocess
import time

OUT = "touchpad-monitor.log"
DEV = "127.0.0.1:5555"  # 示例：按实际 adb connect 地址替换
HOST_LOG = "C:/Program Files/Sunshine/config/sunshine.log"
DURATION = 900
INTERVAL = 5

PAD_KEYS = (
    "com.limelight.LimeLog",
    "InputMethodService: onGenericMotionEvent",
    "HwInputManager",
    "pointercapture",
    "PointerCapture",
)
HOST_KEYS = (
    "touchpad",
    "mouse mode",
    "vmouse",
    "virtual",
    "input::",
    "error",
    "warn",
)

seen = set()
host_off = os.path.getsize(HOST_LOG) if os.path.exists(HOST_LOG) else 0
last_fg = ""
last_hb = time.time()
end_time = time.time() + DURATION


def log(tag, msg):
    stamp = datetime.datetime.now().strftime("%H:%M:%S")
    with open(OUT, "a", encoding="utf-8") as f:
        f.write("[%s][%s] %s\n" % (stamp, tag, msg))


log("SYS", "monitor start, duration %ds, interval %ds" % (DURATION, INTERVAL))

while time.time() < end_time:
    try:
        p = subprocess.run(
            ["adb", "-s", DEV, "shell", "logcat", "-d", "-t", "250"],
            capture_output=True, text=True, timeout=8, errors="ignore",
        )
        for line in p.stdout.splitlines():
            if line in seen or "beginning of" in line:
                continue
            seen.add(line)
            if any(k in line for k in PAD_KEYS):
                log("PAD", line[:260])
        if len(seen) > 30000:
            seen = set(list(seen)[-10000:])
    except Exception as e:
        log("PAD", "ERR " + str(e))

    try:
        q = subprocess.run(
            ["adb", "-s", DEV, "shell", "dumpsys", "activity", "top"],
            capture_output=True, text=True, timeout=8, errors="ignore",
        )
        fg = next((l.strip() for l in q.stdout.splitlines() if "ACTIVITY " in l), "")
        if fg and fg != last_fg:
            last_fg = fg
            log("PAD", "FG " + fg[:180])
    except Exception:
        pass

    try:
        if os.path.exists(HOST_LOG):
            sz = os.path.getsize(HOST_LOG)
            if sz < host_off:
                host_off = 0
            if sz > host_off:
                with open(HOST_LOG, "rb") as f:
                    f.seek(host_off)
                    data = f.read(sz - host_off).decode("utf-8", errors="ignore")
                host_off = sz
                for line in data.splitlines():
                    if any(k in line.lower() for k in HOST_KEYS):
                        log("HOST", line[:260])
    except Exception as e:
        log("HOST", "ERR " + str(e))

    if time.time() - last_hb >= 60:
        last_hb = time.time()
        log("SYS", "alive")
    time.sleep(INTERVAL)

log("SYS", "monitor end")
