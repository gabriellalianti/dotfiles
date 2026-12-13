#!/usr/bin/python3
"""Read both quota windows through the signed-in Codex CLI."""

import datetime
import json
import os
import signal
import subprocess
import time


CODEX = "/opt/homebrew/bin/codex"
SKETCHYBAR = "/opt/homebrew/bin/sketchybar"
ITEM = "codex_usage"


def request(server, method, request_id=None, params=None):
    message = {"method": method}
    if request_id is not None:
        message["id"] = request_id
    if params is not None:
        message["params"] = params
    server.stdin.write(json.dumps(message) + "\n")
    server.stdin.flush()
    if request_id is None:
        return None

    for line in server.stdout:
        reply = json.loads(line)
        if reply.get("id") == request_id:
            return reply["result"]
    raise OSError("Codex app-server closed the connection")


def timed_out(_signal, _frame):
    raise TimeoutError("Codex usage request timed out")


def read_windows():
    with subprocess.Popen(
        [CODEX, "app-server", "--listen", "stdio://"],
        cwd="/",
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as server:
        signal.signal(signal.SIGALRM, timed_out)
        signal.alarm(8)
        try:
            request(server, "initialize", 1, {
                "clientInfo": {"name": "sketchybar_usage", "version": "1.0"},
            })
            request(server, "initialized")
            usage = request(server, "account/rateLimits/read", 2)
        finally:
            signal.alarm(0)
            server.kill()

    buckets = usage.get("rateLimitsByLimitId") or {}
    limits = buckets.get("codex") if buckets else usage.get("rateLimits")
    windows = {}
    for key in ("primary", "secondary"):
        window = (limits or {}).get(key) or {}
        duration = window.get("windowDurationMins")
        used = window.get("usedPercent")
        if duration in (300, 10080) and type(used) is int and 0 <= used <= 100:
            windows[duration] = (f"{100 - used}%", window.get("resetsAt"))
    return windows


def valid_reset(reset):
    return type(reset) is int and 0 < reset < 253402214400


def countdown(reset, now, weekly=False):
    if not valid_reset(reset):
        return ""

    minutes = max(0, (reset - now + 59) // 60)
    hours, minutes = divmod(minutes, 60)
    if weekly and hours >= 24:
        days, hours = divmod(hours, 24)
        return f" {days}d{hours}h"
    if weekly and hours:
        return f" {hours}h"
    if hours:
        return f" {hours}h{minutes}m"
    return f" {minutes}m"


def popup_label(title, percent, reset):
    label = f"{title}: {percent}"
    if valid_reset(reset):
        local = datetime.datetime.fromtimestamp(reset)
        label += f"  ·  Resets {local:%a %H:%M}"
    return label


def main():
    normal = os.environ.get("TEXT_COLOR", "0xffcdd6f4")
    muted = os.environ.get("INACTIVE_COLOR", "0xff6c7086")

    try:
        windows = read_windows()
        if not windows:
            raise ValueError("Codex did not return either usage window")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        # Preserve the last values and dim them when the account read fails.
        changes = ["--set", f"/{ITEM}(\\..*)?/", f"label.color={muted}"]
    else:
        short, short_reset = windows.get(300, ("—", None))
        weekly, weekly_reset = windows.get(10080, ("—", None))
        now = int(time.time())
        short_label = short + countdown(short_reset, now)
        weekly_label = weekly + countdown(weekly_reset, now, weekly=True)
        changes = [
            "--set", ITEM, f"label={short_label} │ {weekly_label}", f"label.color={normal}",
            "--set", f"{ITEM}.short", f"label={popup_label('5-hour', short, short_reset)}",
            f"label.color={normal if 300 in windows else muted}",
            "--set", f"{ITEM}.weekly", f"label={popup_label('Weekly', weekly, weekly_reset)}",
            f"label.color={normal if 10080 in windows else muted}",
        ]
    subprocess.run([SKETCHYBAR, *changes], check=False)


if __name__ == "__main__":
    main()
