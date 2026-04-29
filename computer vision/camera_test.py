import cv2
import platform
import config


def test_cameras():
    backend = cv2.CAP_DSHOW if platform.system() == "Windows" else 0

    working_cameras = []

    for index in config.CAMERA_INDEXES:
        print(f"Testing camera index {index}...")

        if platform.system() == "Windows":
            cap = cv2.VideoCapture(index, backend)
        else:
            cap = cv2.VideoCapture(index)

        if cap.isOpened():
            ret, frame = cap.read()

            if ret and frame is not None:
                print(f"Camera index {index} works.")
                working_cameras.append(index)
            else:
                print(f"Camera index {index} opened but could not read frames.")
        else:
            print(f"Camera index {index} does not open.")

        cap.release()

    if not working_cameras:
        print("No working cameras found.")
        return

    selected_index = working_cameras[0]

    print(f"Opening camera index {selected_index} for preview.")
    print("Press q to quit.")

    if platform.system() == "Windows":
        cap = cv2.VideoCapture(selected_index, backend)
    else:
        cap = cv2.VideoCapture(selected_index)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    while True:
        ret, frame = cap.read()

        if not ret or frame is None:
            print("Failed to read frame.")
            continue

        cv2.imshow("Camera Test", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    test_cameras()