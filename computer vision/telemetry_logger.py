from __future__ import annotations

import csv
import os
import re
from datetime import datetime
from typing import Any, Optional

import config


def _find_float(line: str, label: str):
    m = re.search(rf"{re.escape(label)}:\s*([-+eE\d.]+)", line)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def _find_yes_no(line: str, label: str):
    # Word boundary so "ARMED:" does not match inside "DISARMED:".
    m = re.search(rf"\b{re.escape(label)}:\s*(YES|NO)", line, re.IGNORECASE)
    if not m:
        return None
    return m.group(1).upper() == "YES"


def _find_rearm_seconds(line: str):
    m = re.search(r"REARM_IN:\s*(\d+)\s*s", line, re.IGNORECASE)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def parse_esp32_telemetry_line(line: str) -> Optional[dict[str, Any]]:
    """
    Parse ESP32 status / accelerometer lines from WiFi or USB-serial firmware.

    WiFi (anti_theft_wifi.ino): ``TELEMETRY | BASELINE AX: ...`` or
    ``TELEMETRY | AX: ... | AY: ...``.

    Serial (anti_theft2026_*.ino): ``BASELINE AX: ...`` or ``AX: ... | MOVEMENT: ...``.
    """
    line = line.strip()
    if not line:
        return None

    is_baseline = "BASELINE AX:" in line or (
        line.startswith("TELEMETRY") and "BASELINE" in line
    )
    is_live_pipe = "MOVEMENT:" in line or "THRESHOLD:" in line
    is_wifi_telemetry = line.startswith("TELEMETRY")
    is_serial_baseline = line.startswith("BASELINE AX:")
    is_serial_live = line.startswith("AX:") and "| AY:" in line

    if not (
        is_wifi_telemetry or is_serial_baseline or (is_serial_live and is_live_pipe)
    ):
        return None

    if is_baseline and not is_live_pipe:
        sample_type = "baseline_calibration"
        ax = _find_float(line, "AX")
        ay = _find_float(line, "AY")
        az = _find_float(line, "AZ")
        return {
            "sample_type": sample_type,
            "accel_x": ax,
            "accel_y": ay,
            "accel_z": az,
            "movement_vs_baseline": None,
            "motion_threshold": None,
            "device_armed": None,
            "disarmed_by_peace_sign": None,
            "alarm_triggered": None,
            "wifi_link_up": None,
            "rearm_countdown_seconds": _find_rearm_seconds(line),
        }

    if is_live_pipe or (is_wifi_telemetry and "AX:" in line and not is_baseline):
        sample_type = "live_telemetry"
        return {
            "sample_type": sample_type,
            "accel_x": _find_float(line, "AX"),
            "accel_y": _find_float(line, "AY"),
            "accel_z": _find_float(line, "AZ"),
            "movement_vs_baseline": _find_float(line, "MOVEMENT"),
            "motion_threshold": _find_float(line, "THRESHOLD"),
            "device_armed": _find_yes_no(line, "ARMED"),
            "disarmed_by_peace_sign": _find_yes_no(line, "DISARMED"),
            "alarm_triggered": _find_yes_no(line, "ALARM"),
            "wifi_link_up": _find_yes_no(line, "WIFI"),
            "rearm_countdown_seconds": _find_rearm_seconds(line),
        }

    return None


class TelemetryLogger:
    """Append-only CSV for ESP32 accelerometer / motion status lines."""

    def __init__(self):
        self.enabled = True
        self.log_file = config.IMU_TELEMETRY_LOG_FILE
        self._ensure_header()

    def _ensure_header(self):
        if os.path.exists(self.log_file):
            return
        with open(self.log_file, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([
                "record_timestamp_local",
                "sample_type",
                "accelerometer_x",
                "accelerometer_y",
                "accelerometer_z",
                "movement_vs_baseline",
                "motion_threshold",
                "device_armed",
                "disarmed_by_peace_sign",
                "alarm_triggered",
                "wifi_link_up",
                "rearm_countdown_seconds",
            ])

    def set_enabled(self, enabled: bool):
        self.enabled = bool(enabled)

    def try_log_line(self, line: str) -> bool:
        """
        If ``line`` is parseable telemetry, append one CSV row and return True.
        Otherwise return False (caller may still use the line for other parsing).
        """
        if not self.enabled:
            return False
        parsed = parse_esp32_telemetry_line(line)
        if parsed is None:
            return False
        row = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            parsed["sample_type"],
            parsed["accel_x"],
            parsed["accel_y"],
            parsed["accel_z"],
            parsed["movement_vs_baseline"],
            parsed["motion_threshold"],
            parsed["device_armed"],
            parsed["disarmed_by_peace_sign"],
            parsed["alarm_triggered"],
            parsed["wifi_link_up"],
            parsed["rearm_countdown_seconds"],
        ]
        with open(self.log_file, mode="a", newline="", encoding="utf-8") as file:
            csv.writer(file).writerow(row)
        return True
