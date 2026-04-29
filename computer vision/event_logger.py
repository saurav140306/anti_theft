import csv
import os
from datetime import datetime
import config


class EventLogger:
    def __init__(self):
        self.enabled = True
        self.log_file = config.LOG_FILE
        self.create_file_if_needed()

    def create_file_if_needed(self):
        if not os.path.exists(self.log_file):
            with open(self.log_file, mode="w", newline="") as file:
                writer = csv.writer(file)
                writer.writerow([
                    "timestamp",
                    "state",
                    "score",
                    "reason",
                    "num_hands",
                    "hand_in_zone",
                    "hand_near_zone",
                    "peace_sign_detected",
                    "rapid_motion",
                    "fallback_detected",
                    "largest_area",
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

        with open(self.log_file, mode="a", newline="") as file:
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