from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel

class VideoView(QLabel):
    clicked = Signal(int, int)

    def __init__(self, title):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(320, 220)
        self.setStyleSheet(
            "QLabel { background: #171a20; color: #d7dce2; "
            "border: 1px solid #454b55; border-radius: 6px; }"
        )
        self.setText(title)
        self._frame_size = None
        self._display_rect = None

    def show_frame(self, frame):
        if frame is None:
            return
        import cv2
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
        pix = QPixmap.fromImage(qimg)
        scaled = pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.setPixmap(scaled)
        self._frame_size = (w, h)
        x = (self.width() - scaled.width()) // 2
        y = (self.height() - scaled.height()) // 2
        self._display_rect = (x, y, scaled.width(), scaled.height())

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self._frame_size and self._display_rect:
            x0, y0, dw, dh = self._display_rect
            px, py = event.position().x(), event.position().y()
            if x0 <= px < x0 + dw and y0 <= py < y0 + dh:
                fw, fh = self._frame_size
                ix = int((px - x0) * fw / dw)
                iy = int((py - y0) * fh / dh)
                self.clicked.emit(ix, iy)
        super().mousePressEvent(event)
