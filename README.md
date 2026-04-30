# anti_theft# Anti-Theft System

A two-part anti-theft alarm using a **Python computer vision system** (MediaPipe hand detection) and an **Arduino Nano ESP32** with an MPU9250 accelerometer and buzzer. The system arms automatically on startup, triggers an alarm on motion, and disarms when the user holds a peace sign in front of the camera for 2 seconds. It re-arms automatically after 30 seconds.

---

## How it works

1. The ESP32 monitors physical movement via the MPU9250 accelerometer and sounds the buzzer when movement exceeds a threshold.
2. The Python system watches a webcam feed, detects hands using MediaPipe, and calculates a risk score based on hand position relative to a configurable protected zone.
3. Communication between Python and ESP32 is over USB serial (default) or WiFi TCP socket (optional).
4. Disarming requires a confirmed peace sign gesture held for 2 seconds — fallback skin-colour detection cannot trigger a disarm.

---

## Hardware

| Component | Connection |
|-----------|------------|
| Arduino Nano ESP32 | USB to PC (serial) or WiFi |
| MPU9250 VCC | ESP32 3.3V |
| MPU9250 GND | ESP32 GND |
| MPU9250 SDA | ESP32 A4 / SDA |
| MPU9250 SCL | ESP32 A5 / SCL |
| Buzzer + | ESP32 D6 |
| Buzzer - | ESP32 GND |

---

## Software setup

### Requirements

- Python 3.10+
- Arduino IDE with Nano ESP32 board package

### Python setup

```bash
# Clone the repo
git clone https://github.com/saurav140306/anti_theft.git
cd anti_theft

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

### MediaPipe model

Download `hand_landmarker.task` from the [MediaPipe model cards page](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker) and place it in the project root (same folder as `main.py`). It is excluded from git because of its size.

### Arduino setup

1. Install the `MPU9250_asukiaaa` library via the Arduino Library Manager.
2. Flash `anti_theft2026.ino` (serial) or `anti_theft_wifi.ino` (WiFi) to the ESP32.

---

## Configuration

All settings are in `config.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `SERIAL_PORT` | `COM11` | Serial port for ESP32 (Windows). Use `/dev/ttyUSB0` on Linux. |
| `USE_WIFI` | `False` | Set `True` to connect over WiFi instead of serial |
| `ESP32_WIFI_HOST` | `192.168.1.100` | IP address of the ESP32 (printed on boot when using WiFi firmware) |
| `ESP32_WIFI_PORT` | `8888` | TCP port (must match `TCP_PORT` in the Arduino sketch) |
| `AUTO_ARM_ON_START` | `True` | Arm the ESP32 automatically when Python starts |
| `PEACE_SIGN_HOLD_SECONDS` | `2.0` | How long the peace sign must be held to disarm |
| `PEACE_SIGN_MIN_CONFIDENCE_FRAMES` | `6` | Minimum consecutive frames with a confirmed peace sign |
| `PROTECTED_ZONE_*_RATIO` | varies | Fraction of frame defining the protected zone rectangle |

### Protected zone

The protected zone is defined as ratios of the frame size, so it scales with any camera resolution:

```
X1=0.30, Y1=0.45, X2=0.70, Y2=0.90  (default — centre-bottom of frame)
```

---

## Running

```bash
python main.py
```

### Keyboard controls

| Key | Action |
|-----|--------|
| `q` | Quit |
| `a` | Manually send ARM to ESP32 |
| `x` | Manually send RESET to ESP32 (recalibrates baseline) |
| `l` | Toggle event logging on/off |
| `r` | Reset hand motion tracking |
| `d` | Toggle fallback skin-detection debug overlay |

---

## WiFi setup

1. Copy `secrets.h.template` to `secrets.h` and fill in your WiFi credentials.
   `secrets.h` is in `.gitignore` and must never be committed.
2. Flash `anti_theft_wifi.ino` to the ESP32.
3. Open Serial Monitor at 115200 baud. The ESP32 will print its IP address.
4. Set `ESP32_WIFI_HOST` in `config.py` to that IP address.
5. Set `USE_WIFI = True` in `config.py`.
6. Run `python main.py`.

---

## Serial commands

These can be sent from Python (`a` / `x` keys) or directly from Arduino Serial Monitor:

| Command | Effect |
|---------|--------|
| `ARM` | Arm system and recalibrate accelerometer baseline |
| `DISARM` | Disarm system and stop buzzer (auto re-arms after 30s) |
| `RESET` | Stop buzzer, stay armed, recalibrate baseline |

---

## Status messages from ESP32

| Message | Meaning |
|---------|---------|
| `STATUS: ARMED` | System is armed and monitoring |
| `STATUS: DISARMED_BY_PEACE_SIGN` | Disarmed successfully |
| `STATUS: AUTO_REARM_TIMER_STARTED_30_SECONDS` | 30-second countdown started |
| `STATUS: AUTO_REARMING_AFTER_30_SECONDS` | Re-arming now |
| `STATUS: CALIBRATION_COMPLETE` | Baseline calibration finished |
| `STATUS: RESET_COMPLETE_ARMED` | Reset and recalibration done |
| `TELEMETRY | ...` | High-frequency sensor data (filtered out by Python) |

---

## Project structure

```
anti_theft/
├── main.py                  # Main loop — orchestrates all modules
├── config.py                # All settings and thresholds
├── camera_manager.py        # Webcam open/read/release
├── hand_detector.py         # MediaPipe hand detection and peace sign logic
├── risk_engine.py           # Risk scoring from detection results
├── event_logger.py          # CSV event logging
├── esp32_serial.py          # ESP32 communication over USB serial
├── esp32_wifi.py            # ESP32 communication over WiFi TCP
├── camera_test.py           # Standalone camera test utility
├── anti_theft2026.ino       # Arduino firmware (serial version)
├── anti_theft_wifi.ino      # Arduino firmware (WiFi version)
├── secrets.h                # WiFi credentials — NOT in git
├── requirements.txt         # Python dependencies
└── .gitignore
```

---

## Dependencies

```
opencv-python
mediapipe
numpy
pyserial
```

Install with: `pip install -r requirements.txt`
