# =========================
# Camera settings
# =========================

CAMERA_INDEXES = [0, 1, 2, 3]
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# =========================
# MediaPipe settings
# =========================

MAX_NUM_HANDS = 2
MIN_DETECTION_CONFIDENCE = 0.6
MIN_TRACKING_CONFIDENCE = 0.6

# =========================
# Protected zone
# =========================

PROTECTED_ZONE_X1_RATIO = 0.30
PROTECTED_ZONE_Y1_RATIO = 0.45
PROTECTED_ZONE_X2_RATIO = 0.70
PROTECTED_ZONE_Y2_RATIO = 0.90

# =========================
# Fallback green-box detection
# =========================
# IMPORTANT:
# Fallback is VISUAL ONLY.
# It does NOT disarm the alarm.
# It does NOT affect hand_in_zone or hand_near_zone.

SHOW_DEBUG_MASK = False
SHOW_FALLBACK_DETECTION = False

FALLBACK_MIN_AREA = 8000
FALLBACK_THRESHOLD = 170

FALLBACK_BOX_COLOR = (0, 255, 0)
FALLBACK_TEXT_COLOR = (0, 255, 0)

DEBUG_MASK_WIDTH = 120
DEBUG_MASK_HEIGHT = 90

# =========================
# Risk scoring
# =========================

HAND_IN_ZONE_SCORE = 60
HAND_NEAR_ZONE_SCORE = 35
RAPID_HAND_MOTION_SCORE = 25
MULTIPLE_HANDS_SCORE = 15

# Fallback scores are intentionally 0 — fallback is visual only
FALLBACK_DETECTION_SCORE = 0
FALLBACK_ZONE_SCORE = 0

WARNING_SCORE_THRESHOLD = 35
SUSPICIOUS_SCORE_THRESHOLD = 60
ALARM_SCORE_THRESHOLD = 85

RAPID_MOTION_THRESHOLD_PIXELS = 45

# =========================
# Logging
# =========================
# Two CSV streams: camera/vision vs ESP32 IMU-style telemetry.

VISION_LOG_FILE = "camera_vision_risk_events.csv"
IMU_TELEMETRY_LOG_FILE = "esp32_imu_telemetry.csv"

# Deprecated: use VISION_LOG_FILE. Kept for any external scripts.
LOG_FILE = VISION_LOG_FILE

# =========================
# ESP32 transport selection
# =========================

# Set USE_WIFI = True to connect over WiFi instead of serial.
# When True, ESP32_WIFI_HOST and ESP32_WIFI_PORT are used.
# When False, SERIAL_PORT and BAUD_RATE are used.
USE_WIFI = True

# =========================
# ESP32 serial settings (USE_WIFI = False)
# =========================

SERIAL_PORT = "COM11"
BAUD_RATE = 115200

# =========================
# ESP32 WiFi settings (USE_WIFI = True)
# =========================

# Set this to the IP address shown in the ESP32 serial monitor on boot.
ESP32_WIFI_HOST = "192.168.4.1"
ESP32_WIFI_PORT = 8888

# =========================
# Startup behaviour
# =========================

# Automatically arm ESP32 when Python starts
AUTO_ARM_ON_START = True

# =========================
# Peace sign disarm settings
# =========================

# Peace sign must be held this long before sending DISARM
PEACE_SIGN_HOLD_SECONDS = 2.0

# Must detect real MediaPipe hand peace sign this many frames
PEACE_SIGN_MIN_CONFIDENCE_FRAMES = 6

# Prevent repeated DISARM commands
PEACE_SIGN_COOLDOWN_SECONDS = 5.0