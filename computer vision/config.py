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

SHOW_DEBUG_MASK = True
SHOW_FALLBACK_DETECTION = True

FALLBACK_MIN_AREA = 2500
FALLBACK_THRESHOLD = 120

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
FALLBACK_DETECTION_SCORE = 25
FALLBACK_ZONE_SCORE = 45

WARNING_SCORE_THRESHOLD = 35
SUSPICIOUS_SCORE_THRESHOLD = 60
ALARM_SCORE_THRESHOLD = 85

RAPID_MOTION_THRESHOLD_PIXELS = 45

# =========================
# Logging
# =========================

LOG_FILE = "hand_detection_events.csv"

# =========================
# ESP32 serial integration
# =========================

SERIAL_PORT = "COM11"
BAUD_RATE = 115200

# Automatically arm ESP32 when Python starts
AUTO_ARM_ON_START = True

# =========================
# Peace sign disarm settings
# =========================

# Peace sign must be held this long before sending DISARM
PEACE_SIGN_HOLD_SECONDS = 3.0

# Must detect a clear peace sign this many frames before hold timer starts
PEACE_SIGN_MIN_CONFIDENCE_FRAMES = 20

# Prevent repeated DISARM commands
PEACE_SIGN_COOLDOWN_SECONDS = 6.0