import cv2

class VideoSource:
    """Small wrapper around cv2.VideoCapture for files and cameras."""
    def __init__(self):
        self.cap = None
        self.kind = None

    def open_file(self, path):
        self.release()
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            cap.release()
            return False
        self.cap = cap
        self.kind = "file"
        return True

    def open_camera(self, index=0):
        self.release()
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            return False
        self.cap = cap
        self.kind = "camera"
        return True

    def read(self):
        if self.cap is None:
            return False, None
        return self.cap.read()

    def rewind(self):
        if self.cap is not None and self.kind == "file":
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    def fps(self):
        if self.cap is None:
            return 0.0
        value = self.cap.get(cv2.CAP_PROP_FPS)
        return value if value and value > 0 else 25.0

    def release(self):
        if self.cap is not None:
            self.cap.release()
        self.cap = None
        self.kind = None

    def is_open(self):
        return self.cap is not None and self.cap.isOpened()
