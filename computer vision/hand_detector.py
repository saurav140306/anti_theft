import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
from pathlib import Path
import config


class HandDetector:
    def __init__(self):
        # Use an absolute path so this works regardless of working directory
        self.model_path = str(Path(__file__).parent / "hand_landmarker.task")

        base_options = python.BaseOptions(model_asset_path=self.model_path)

        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_hands=config.MAX_NUM_HANDS,
            min_hand_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
        )

        self.landmarker = vision.HandLandmarker.create_from_options(options)

        self.previous_centers = []
        self.show_debug = config.SHOW_DEBUG_MASK
        self.show_fallback = config.SHOW_FALLBACK_DETECTION

        self.hand_connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),
            (0, 5), (5, 6), (6, 7), (7, 8),
            (5, 9), (9, 10), (10, 11), (11, 12),
            (9, 13), (13, 14), (14, 15), (15, 16),
            (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
        ]

    def toggle_debug(self):
        self.show_debug = not self.show_debug
        self.show_fallback = self.show_debug
        return self.show_debug

    def reset_motion_tracking(self):
        self.previous_centers = []

    def close(self):
        self.landmarker.close()

    def get_protected_zone(self, frame):
        height, width, _ = frame.shape

        x1 = int(width * config.PROTECTED_ZONE_X1_RATIO)
        y1 = int(height * config.PROTECTED_ZONE_Y1_RATIO)
        x2 = int(width * config.PROTECTED_ZONE_X2_RATIO)
        y2 = int(height * config.PROTECTED_ZONE_Y2_RATIO)

        return x1, y1, x2, y2

    def point_inside_rect(self, x, y, rect):
        x1, y1, x2, y2 = rect
        return x1 <= x <= x2 and y1 <= y <= y2

    def point_near_rect(self, x, y, rect, margin=70):
        x1, y1, x2, y2 = rect
        return (
            x1 - margin <= x <= x2 + margin
            and y1 - margin <= y <= y2 + margin
        )

    def boxes_overlap(self, box, zone):
        bx1, by1, bx2, by2 = box
        zx1, zy1, zx2, zy2 = zone

        overlap_x1 = max(bx1, zx1)
        overlap_y1 = max(by1, zy1)
        overlap_x2 = min(bx2, zx2)
        overlap_y2 = min(by2, zy2)

        return overlap_x1 < overlap_x2 and overlap_y1 < overlap_y2

    def box_center_inside_zone(self, box, zone):
        bx1, by1, bx2, by2 = box

        center_x = int((bx1 + bx2) / 2)
        center_y = int((by1 + by2) / 2)

        return self.point_inside_rect(center_x, center_y, zone)

    def calculate_hand_center(self, landmarks, width, height):
        xs = []
        ys = []

        for landmark in landmarks:
            xs.append(int(landmark.x * width))
            ys.append(int(landmark.y * height))

        return int(np.mean(xs)), int(np.mean(ys))

    def detect_rapid_motion(self, current_centers):
        if not self.previous_centers or not current_centers:
            self.previous_centers = current_centers
            return False

        rapid_motion = False

        for current in current_centers:
            for previous in self.previous_centers:
                distance = np.linalg.norm(np.array(current) - np.array(previous))

                if distance > config.RAPID_MOTION_THRESHOLD_PIXELS:
                    rapid_motion = True
                    break

        self.previous_centers = current_centers
        return rapid_motion

    def detect_peace_sign(self, landmarks):
        """
        Peace sign detection using ONLY MediaPipe hand landmarks.

        This ignores:
        - face
        - background
        - fallback green boxes
        - protected zone
        - random objects

        Required:
        - index finger extended
        - middle finger extended
        - ring finger folded
        - pinky finger folded
        """

        INDEX_TIP = 8
        INDEX_PIP = 6
        INDEX_MCP = 5

        MIDDLE_TIP = 12
        MIDDLE_PIP = 10
        MIDDLE_MCP = 9

        RING_TIP = 16
        RING_PIP = 14

        PINKY_TIP = 20
        PINKY_PIP = 18

        WRIST = 0

        # Estimate hand size using wrist to middle knuckle
        hand_size = abs(landmarks[WRIST].y - landmarks[MIDDLE_MCP].y)

        # If the hand is tiny/unclear, ignore it
        if hand_size < 0.05:
            return False

        # Smaller y means higher on the screen
        index_extended = (
            landmarks[INDEX_TIP].y < landmarks[INDEX_PIP].y - hand_size * 0.18
            and landmarks[INDEX_TIP].y < landmarks[INDEX_MCP].y - hand_size * 0.30
        )

        middle_extended = (
            landmarks[MIDDLE_TIP].y < landmarks[MIDDLE_PIP].y - hand_size * 0.18
            and landmarks[MIDDLE_TIP].y < landmarks[MIDDLE_MCP].y - hand_size * 0.30
        )

        ring_folded = landmarks[RING_TIP].y > landmarks[RING_PIP].y - hand_size * 0.02
        pinky_folded = landmarks[PINKY_TIP].y > landmarks[PINKY_PIP].y - hand_size * 0.02

        # Index and middle should be separated enough
        finger_separation = abs(landmarks[INDEX_TIP].x - landmarks[MIDDLE_TIP].x)
        fingers_separated = finger_separation > 0.025

        # Ring/pinky tips should be clearly lower than index/middle tips
        folded_lower = (
            landmarks[RING_TIP].y > landmarks[INDEX_TIP].y + hand_size * 0.20
            and landmarks[PINKY_TIP].y > landmarks[MIDDLE_TIP].y + hand_size * 0.20
        )

        return (
            index_extended
            and middle_extended
            and ring_folded
            and pinky_folded
            and fingers_separated
            and folded_lower
        )

    def draw_hand_landmarks(self, frame, landmarks):
        height, width, _ = frame.shape

        points = []

        for landmark in landmarks:
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            points.append((x, y))

        for start_idx, end_idx in self.hand_connections:
            if start_idx < len(points) and end_idx < len(points):
                cv2.line(
                    frame,
                    points[start_idx],
                    points[end_idx],
                    (0, 255, 0),
                    2,
                )

        for point in points:
            cv2.circle(frame, point, 4, (0, 0, 255), -1)

    def fallback_green_box_detection(self, frame, protected_zone):
        """
        Fallback green-box detection is VISUAL ONLY.

        It does NOT:
        - disarm the system
        - affect hand_in_zone
        - affect hand_near_zone
        - authorise peace sign
        """

        fallback_boxes = []
        largest_area = 0
        fallback_detected = False
        fallback_overlaps_zone = False
        fallback_center_in_zone = False

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        lower_skin = np.array([0, 25, 40], dtype=np.uint8)
        upper_skin = np.array([25, 255, 255], dtype=np.uint8)
        skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        _, bright_mask = cv2.threshold(
            gray,
            config.FALLBACK_THRESHOLD,
            255,
            cv2.THRESH_BINARY,
        )

        mask = cv2.bitwise_and(skin_mask, bright_mask)

        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.dilate(mask, kernel, iterations=2)

        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )

        for contour in contours:
            area = cv2.contourArea(contour)

            if area < config.FALLBACK_MIN_AREA:
                continue

            x, y, w, h = cv2.boundingRect(contour)

            x1 = x
            y1 = y
            x2 = x + w
            y2 = y + h

            box = (x1, y1, x2, y2)

            fallback_boxes.append(box)
            largest_area = max(largest_area, area)
            fallback_detected = True

            if self.boxes_overlap(box, protected_zone):
                fallback_overlaps_zone = True

            if self.box_center_inside_zone(box, protected_zone):
                fallback_center_in_zone = True

            if self.show_fallback:
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    config.FALLBACK_BOX_COLOR,
                    2,
                )

                cv2.putText(
                    frame,
                    f"Area: {int(area)}",
                    (x1, max(y1 - 8, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    config.FALLBACK_TEXT_COLOR,
                    2,
                )

        debug_mask = cv2.resize(
            mask,
            (config.DEBUG_MASK_WIDTH, config.DEBUG_MASK_HEIGHT),
        )

        return {
            "fallback_detected": fallback_detected,
            "fallback_boxes": fallback_boxes,
            "largest_area": largest_area,
            "debug_mask": debug_mask,
            "fallback_overlaps_zone": fallback_overlaps_zone,
            "fallback_center_in_zone": fallback_center_in_zone,
        }

    def draw_debug_mask_preview(self, frame, debug_mask):
        if debug_mask is None or not self.show_debug:
            return frame

        height, width, _ = frame.shape

        mask_bgr = cv2.cvtColor(debug_mask, cv2.COLOR_GRAY2BGR)

        x1 = width - config.DEBUG_MASK_WIDTH - 10
        y1 = 10
        x2 = x1 + config.DEBUG_MASK_WIDTH
        y2 = y1 + config.DEBUG_MASK_HEIGHT

        if x1 < 0 or y1 < 0 or x2 > width or y2 > height:
            return frame

        frame[y1:y2, x1:x2] = mask_bgr

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            config.FALLBACK_BOX_COLOR,
            2,
        )

        cv2.putText(
            frame,
            "MASK",
            (x1, y2 + 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            config.FALLBACK_TEXT_COLOR,
            2,
        )

        return frame

    def process_frame(self, frame):
        frame = cv2.flip(frame, 1)

        height, width, _ = frame.shape
        protected_zone = self.get_protected_zone(frame)

        x1, y1, x2, y2 = protected_zone

        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 255), 2)
        cv2.putText(
            frame,
            "PROTECTED ZONE",
            (x1, max(y1 - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
        )

        # Fallback detection is visual only — does not affect risk score
        fallback_data = self.fallback_green_box_detection(frame, protected_zone)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        result = self.landmarker.detect(mp_image)

        hands_detected = False
        num_hands = 0
        hand_in_zone = False
        hand_near_zone = False
        peace_sign_detected = False
        hand_centers = []

        if result.hand_landmarks:
            hands_detected = True
            num_hands = len(result.hand_landmarks)

            for hand_landmarks in result.hand_landmarks:
                self.draw_hand_landmarks(frame, hand_landmarks)

                # ONLY MediaPipe hand landmarks can trigger peace sign
                if self.detect_peace_sign(hand_landmarks):
                    peace_sign_detected = True

                    cv2.putText(
                        frame,
                        "PEACE SIGN DETECTED",
                        (20, 165),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.65,
                        (255, 0, 255),
                        2,
                    )

                center_x, center_y = self.calculate_hand_center(
                    hand_landmarks,
                    width,
                    height,
                )

                hand_centers.append((center_x, center_y))

                cv2.circle(frame, (center_x, center_y), 8, (255, 0, 0), -1)

                for landmark in hand_landmarks:
                    px = int(landmark.x * width)
                    py = int(landmark.y * height)

                    if self.point_inside_rect(px, py, protected_zone):
                        hand_in_zone = True

                    if self.point_near_rect(px, py, protected_zone):
                        hand_near_zone = True

        # IMPORTANT:
        # Fallback/face/background does NOT affect hand_in_zone or hand_near_zone.
        # Fallback is visual only.

        rapid_motion = self.detect_rapid_motion(hand_centers)

        frame = self.draw_debug_mask_preview(frame, fallback_data["debug_mask"])

        detection = {
            "hands_detected": hands_detected,
            "num_hands": num_hands,
            "hand_in_zone": hand_in_zone,
            "hand_near_zone": hand_near_zone,
            "peace_sign_detected": peace_sign_detected,
            "rapid_motion": rapid_motion,
            "hand_centers": hand_centers,
            "protected_zone": protected_zone,
            "fallback_detected": fallback_data["fallback_detected"],
            "fallback_boxes": fallback_data["fallback_boxes"],
            "largest_area": fallback_data["largest_area"],
            "debug_mask": fallback_data["debug_mask"],
            "fallback_overlaps_zone": fallback_data["fallback_overlaps_zone"],
            "fallback_center_in_zone": fallback_data["fallback_center_in_zone"],
        }

        return frame, detection