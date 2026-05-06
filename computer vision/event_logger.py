import csv
import os
from datetime import datetime
import config


class EventLogger:
    def __init__(self):
        self.enabled = True
        self.log_file = config.VISION_LOG_FILE
        self.create_file_if_needed()

    def create_file_if_needed(self):
        if not os.path.exists(self.log_file):
            with open(self.log_file, mode="w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([
                    "record_timestamp_local",
                    "risk_state",
                    "risk_score",
                    "risk_reason_summary",
                    "hand_count_detected",
                    "hand_center_in_protected_zone",
                    "hand_near_protected_zone",
                    "peace_sign_gesture_detected",
                    "rapid_hand_motion_detected",
                    "fallback_blob_detected_visual_only",
                    "largest_fallback_contour_area_pixels",
                ])

    def toggle_logging(self):
        self.enabled = not self.enabled
        return self.enabled

    def log_event(self, risk, detection):
        if not self.enabled:
            return

        # Log non-safe events or peace sign events
        if risk["state"] == "SAFE" and not detection.get("peace_sign_detected", False):
            return

        with open(self.log_file, mode="a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                risk["state"],
                risk["score"],
                risk["reason"],
                detection["num_hands"],
                detection["hand_in_zone"],
                detection["hand_near_zone"],
                detection.get("peace_sign_detected", False),
                detection["rapid_motion"],
                detection["fallback_detected"],
                int(detection["largest_area"]),
            ])