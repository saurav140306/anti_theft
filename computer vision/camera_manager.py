import cv2
import platform
import config


class CameraManager:
    def __init__(self):
        self.cap = None
        self.camera_index = None

    def open_camera(self):
        backend = cv2.CAP_DSHOW if platform.system() == "Windows" else 0

        for index in config.CAMERA_INDEXES:
            print(f"Trying camera index {index}...")

            if platform.system() == "Windows":
                cap = cv2.VideoCapture(index, backend)
            else:
                cap = cv2.VideoCapture(index)

            if not cap.isOpened():
                cap.release()
                continue

            cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

            ret, frame = cap.read()

            if ret and frame is not None:
                self.cap = cap
                self.camera_index = index
                print(f"Camera opened successfully on index {index}")
                return True

            cap.release()

        print("ERROR: Could not open any webcam.")
        return False

    def read_frame(self):
        if self.cap is None:
            return None

        ret, frame = self.cap.read()

        if not ret or frame is None:
            return None

        return frame

    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None