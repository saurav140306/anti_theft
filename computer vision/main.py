import cv2
import time
import config
from camera_manager import CameraManager
from hand_detector import HandDetector
from risk_engine import RiskEngine
from event_logger import EventLogger
from telemetry_logger import TelemetryLogger

if config.USE_WIFI:
    from esp32_wifi import ESP32WiFi
else:
    from esp32_serial import ESP32Serial


def draw_dashboard(
    frame,
    detection,
    risk,
    logging_enabled,
    debug_enabled,
    esp32_connected,
    armed_state,
    disarmed_confirmed,
    rearm_countdown,
):
    state = risk["state"]
    score = risk["score"]

    if state == "SAFE":
        state_color = (0, 255, 0)
    elif state == "WARNING":
        state_color = (0, 255, 255)
    elif state == "SUSPICIOUS":
        state_color = (0, 165, 255)
    else:
        state_color = (0, 0, 255)

    green = config.FALLBACK_TEXT_COLOR
    white = (255, 255, 255)
    pink = (255, 0, 255)
    orange = (0, 165, 255)

    cv2.rectangle(frame, (10, 10), (370, 165), (0, 0, 0), -1)

    if detection["peace_sign_detected"]:
        detection_status = "PEACE"
        detection_color = pink
    elif detection["hands_detected"]:
        detection_status = "HAND"
        detection_color = green
    elif detection["fallback_detected"]:
        detection_status = "FALLBACK"
        detection_color = green
    else:
        detection_status = "NO HAND"
        detection_color = white

    esp32_status = "ESP32 OK" if esp32_connected else "NO ESP32"
    transport = "WiFi" if config.USE_WIFI else "Serial"

    if disarmed_confirmed:
        alarm_status = "DISARMED"
    elif armed_state:
        alarm_status = "ARMED"
    else:
        alarm_status = "UNKNOWN"

    cv2.putText(
        frame,
        f"{detection_status} | {state}",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        detection_color if detection_status == "PEACE" else state_color,
        2,
    )

    cv2.putText(
        frame,
        f"Score:{score} Hands:{detection['num_hands']}",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        white,
        1,
    )

    cv2.putText(
        frame,
        f"Area:{int(detection['largest_area'])} Th:{config.FALLBACK_THRESHOLD}",
        (20, 85),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        green,
        1,
    )

    cv2.putText(
        frame,
        f"{esp32_status} [{transport}] | {alarm_status}",
        (20, 110),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        white,
        1,
    )

    cv2.putText(
        frame,
        f"Log:{'ON' if logging_enabled else 'OFF'} Debug:{'ON' if debug_enabled else 'OFF'}",
        (20, 135),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        white,
        1,
    )

    # Show re-arm countdown if disarmed
    if disarmed_confirmed and rearm_countdown is not None:
        cv2.putText(
            frame,
            f"Re-arm in: {rearm_countdown}s",
            (20, 158),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            orange,
            1,
        )


def main():
    camera = CameraManager()
    detector = HandDetector()
    risk_engine = RiskEngine()
    logger = EventLogger()
    telemetry_logger = TelemetryLogger()

    # Connect to ESP32 via WiFi or Serial based on config
    if config.USE_WIFI:
        esp32 = ESP32WiFi(config.ESP32_WIFI_HOST, config.ESP32_WIFI_PORT)
    else:
        esp32 = ESP32Serial(config.SERIAL_PORT, config.BAUD_RATE)

    esp32.connect()

    peace_start_time = None
    peace_frame_count = 0
    last_disarm_attempt_time = 0

    armed_state = False
    disarmed_confirmed = False
    rearm_countdown = None  # seconds until auto re-arm (from ESP32 telemetry)

    # Arm ESP32 immediately when Python starts
    if esp32.connected and getattr(config, "AUTO_ARM_ON_START", True):
        print("Auto-arming ESP32...")
        esp32.send_command("ARM")
        armed_state = True
        disarmed_confirmed = False
        time.sleep(1)

    if not camera.open_camera():
        print("Could not start program because no webcam was found.")
        esp32.close()
        return

    print("MediaPipe + ESP32 Peace Sign Disarm System Started")
    print(f"Vision CSV: {config.VISION_LOG_FILE}")
    print(f"IMU telemetry CSV: {config.IMU_TELEMETRY_LOG_FILE}")
    print(f"Transport: {'WiFi' if config.USE_WIFI else 'Serial'}")
    print("System arms automatically on startup.")
    print("Controls:")
    print("  q = quit")
    print("  l = toggle CSV logging (vision + IMU telemetry)")
    print("  r = reset hand motion tracking")
    print("  d = toggle fallback debug display")
    print("  a = manually send ARM to ESP32")
    print("  x = manually send RESET to ESP32")

    while True:
        frame = camera.read_frame()

        if frame is None:
            print("Warning: failed to read webcam frame.")
            continue

        frame, detection = detector.process_frame(frame)
        risk = risk_engine.calculate_risk(detection)

        current_time = time.time()

        # Read and handle ESP32 messages
        for line in esp32.read_lines():

            # High-frequency accelerometer / status lines: CSV only, no console spam
            if (
                line.startswith("TELEMETRY")
                or line.startswith("AX:")
                or line.startswith("BASELINE")
            ):
                telemetry_logger.try_log_line(line)
                if "REARM_IN:" in line:
                    try:
                        rearm_countdown = int(line.split("REARM_IN:")[1].split("s")[0].strip())
                    except (ValueError, IndexError):
                        pass
                continue

            print("ESP32:", line)

            if "COMMAND_RECEIVED: DISARM" in line:
                print("ESP32 received DISARM command.")

            elif "COMMAND_RECEIVED: ARM" in line:
                print("ESP32 received ARM command.")

            elif "COMMAND_RECEIVED: RESET" in line:
                print("ESP32 received RESET command.")

            elif "STATUS: AUTO_REARMING" in line or "STATUS: AUTO_RECALIBRATING" in line:
                print("ESP32 is auto re-arming and recalibrating...")

            elif "STATUS: DISARMED_BY_PEACE_SIGN" in line:
                print("ESP32 confirmed disarm.")
                armed_state = False
                disarmed_confirmed = True
                rearm_countdown = 30

            elif "STATUS: ARMED" in line:
                print("ESP32 confirmed armed.")
                armed_state = True
                disarmed_confirmed = False
                rearm_countdown = None

            elif "STATUS: RESET_COMPLETE_ARMED" in line:
                print("ESP32 confirmed reset and armed.")
                armed_state = True
                disarmed_confirmed = False
                rearm_countdown = None

            elif "STATUS: CALIBRATION_COMPLETE" in line:
                print("ESP32 calibration complete.")

            elif "STATUS: UNKNOWN_COMMAND" in line:
                print(f"ESP32 did not recognise a command: {line}")

        # Disarm ONLY from MediaPipe hand-landmark peace sign.
        # Does not use fallback/face/background/object detection.
        if detection.get("peace_sign_detected", False):
            peace_frame_count += 1

            cv2.putText(
                frame,
                f"Peace Frames: {peace_frame_count}/{config.PEACE_SIGN_MIN_CONFIDENCE_FRAMES}",
                (20, 190),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 0, 255),
                2,
            )

            if peace_frame_count >= config.PEACE_SIGN_MIN_CONFIDENCE_FRAMES:
                if peace_start_time is None:
                    peace_start_time = current_time

                held_time = current_time - peace_start_time

                cv2.putText(
                    frame,
                    f"Peace Hold: {held_time:.1f}s / {config.PEACE_SIGN_HOLD_SECONDS}s",
                    (20, 215),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 0, 255),
                    2,
                )

                # Keep sending DISARM once per second while peace sign is held
                # until ESP32 confirms STATUS: DISARMED_BY_PEACE_SIGN.
                if held_time >= config.PEACE_SIGN_HOLD_SECONDS and not disarmed_confirmed:
                    if current_time - last_disarm_attempt_time > 1.0:
                        print("Peace sign accepted. Sending DISARM to ESP32...")
                        esp32.send_command("DISARM")
                        last_disarm_attempt_time = current_time

        else:
            peace_frame_count = 0
            peace_start_time = None

        logger.log_event(risk, detection)

        draw_dashboard(
            frame,
            detection,
            risk,
            logger.enabled,
            detector.show_debug,
            esp32.connected,
            armed_state,
            disarmed_confirmed,
            rearm_countdown,
        )

        cv2.imshow("MediaPipe Hand Anti-Theft System", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        elif key == ord("l"):
            logging_status = logger.toggle_logging()
            telemetry_logger.set_enabled(logging_status)
            print(
                f"CSV logging {'enabled' if logging_status else 'disabled'} "
                f"({config.VISION_LOG_FILE}, {config.IMU_TELEMETRY_LOG_FILE})"
            )

        elif key == ord("r"):
            detector.reset_motion_tracking()
            print("Hand motion tracking reset.")

        elif key == ord("d"):
            debug_status = detector.toggle_debug()
            print(f"Fallback debug display {'enabled' if debug_status else 'disabled'}")

        elif key == ord("a"):
            print("Manually sending ARM to ESP32...")
            sent = esp32.send_command("ARM")
            if sent:
                armed_state = True
                disarmed_confirmed = False
                rearm_countdown = None
                peace_start_time = None
                peace_frame_count = 0

        elif key == ord("x"):
            print("Manually sending RESET to ESP32...")
            sent = esp32.send_command("RESET")
            if sent:
                armed_state = True
                disarmed_confirmed = False
                rearm_countdown = None
                peace_start_time = None
                peace_frame_count = 0

    camera.release()
    detector.close()
    esp32.close()
    cv2.destroyAllWindows()
    print("Program closed.")


if __name__ == "__main__":
    main()