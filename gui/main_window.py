import json
from pathlib import Path

import cv2
import numpy as np
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QLabel, QPushButton, QFileDialog,
    QHBoxLayout, QVBoxLayout, QMessageBox, QGroupBox
)

from core.video_source import VideoSource
from core.ipm import IPMTransformer
from gui.video_view import VideoView

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BEV Advanced | Automotive Vision")
        self.resize(1250, 720)

        self.source = VideoSource()
        self.transformer = IPMTransformer(output_size=(640, 360))
        self.current_frame = None
        self.playing = False
        self.selecting = False
        self.points = []
        self.calibration_path = Path("config/calibration/default.json")

        self.original_view = VideoView("Original camera / video")
        self.bev_view = VideoView("Bird's-Eye View")
        self.original_view.clicked.connect(self.on_image_clicked)

        self.status_label = QLabel("Open a video or connect a USB camera.")
        self.points_label = QLabel("Calibration points: 0 / 4")
        self.status_label.setStyleSheet("color:#cbd5e1; padding:5px;")
        self.points_label.setStyleSheet("padding:5px;")

        self._build_ui()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        title = QLabel("BEV Advanced — Perspective to Bird's-Eye View")
        title.setStyleSheet("font-size:20px; font-weight:600; padding:8px;")
        root.addWidget(title)

        views = QHBoxLayout()
        left_box = QGroupBox("Original")
        left_layout = QVBoxLayout(left_box)
        left_layout.addWidget(self.original_view)
        right_box = QGroupBox("Bird's-Eye View")
        right_layout = QVBoxLayout(right_box)
        right_layout.addWidget(self.bev_view)
        views.addWidget(left_box, 1)
        views.addWidget(right_box, 1)
        root.addLayout(views, 1)

        controls = QHBoxLayout()
        self.open_button = QPushButton("Open Video")
        self.camera_button = QPushButton("USB Camera")
        self.play_button = QPushButton("Play")
        self.calibrate_button = QPushButton("Select 4 Points")
        self.clear_button = QPushButton("Clear Calibration")
        self.save_button = QPushButton("Save Calibration")
        for button in (self.open_button, self.camera_button, self.play_button,
                       self.calibrate_button, self.clear_button, self.save_button):
            controls.addWidget(button)
        root.addLayout(controls)
        root.addWidget(self.points_label)
        root.addWidget(self.status_label)

        self.open_button.clicked.connect(self.open_video)
        self.camera_button.clicked.connect(self.open_camera)
        self.play_button.clicked.connect(self.toggle_play)
        self.calibrate_button.clicked.connect(self.start_calibration)
        self.clear_button.clicked.connect(self.clear_calibration)
        self.save_button.clicked.connect(self.save_calibration)

        self.setStyleSheet("""
            QMainWindow, QWidget { background:#222831; color:#eeeeee; }
            QGroupBox { border:1px solid #59616d; border-radius:7px;
                        margin-top:10px; padding:8px; font-weight:600; }
            QPushButton { background:#394452; border:1px solid #64748b;
                          border-radius:5px; padding:9px 12px; }
            QPushButton:hover { background:#4b5b70; }
            QPushButton:pressed { background:#263241; }
        """)

    def open_video(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select video", "", "Video files (*.mp4 *.avi *.mov *.mkv)"
        )
        if not path:
            return
        if not self.source.open_file(path):
            QMessageBox.critical(self, "Video error", "Could not open the selected video.")
            return
        self.playing = False
        self.play_button.setText("Play")
        self.points = []
        self.transformer.clear()
        self.status_label.setText(f"Loaded: {path}")
        self.update_frame()

    def open_camera(self):
        if not self.source.open_camera(0):
            QMessageBox.critical(
                self, "Camera error",
                "Could not open camera 0. Check the USB camera connection or index."
            )
            return
        self.playing = True
        self.play_button.setText("Pause")
        self.points = []
        self.transformer.clear()
        self.status_label.setText("USB camera connected.")
        self.update_frame()

    def toggle_play(self):
        if not self.source.is_open():
            self.status_label.setText("Open a video or camera first.")
            return
        self.playing = not self.playing
        self.play_button.setText("Pause" if self.playing else "Play")

    def start_calibration(self):
        if self.current_frame is None:
            self.status_label.setText("Load a video or camera before calibration.")
            return
        # Freeze the current frame so all four clicks refer to the same image.
        self.playing = False
        self.play_button.setText("Play")
        self.points = []
        self.transformer.clear()
        self.selecting = True
        self.points_label.setText("Calibration points: 0 / 4 — click TL, TR, BR, BL")
        self.status_label.setText("Click four road-plane points: top-left, top-right, bottom-right, bottom-left.")

    def on_image_clicked(self, x, y):
        if not self.selecting or self.current_frame is None or len(self.points) >= 4:
            return
        self.points.append([x, y])
        self.points_label.setText(f"Calibration points: {len(self.points)} / 4")
        if len(self.points) == 4:
            try:
                self.transformer.set_points(self.points)
                self.selecting = False
                self.status_label.setText("Homography calculated. BEV is active.")
            except ValueError as exc:
                self.points = []
                self.transformer.clear()
                self.points_label.setText("Calibration points: 0 / 4")
                self.status_label.setText(f"Invalid points: {exc}")

    def clear_calibration(self):
        self.points = []
        self.selecting = False
        self.transformer.clear()
        self.points_label.setText("Calibration points: 0 / 4")
        self.status_label.setText("Calibration cleared.")

    def save_calibration(self):
        if self.transformer.matrix is None or self.current_frame is None:
            self.status_label.setText("Select four valid points first.")
            return
        self.calibration_path.parent.mkdir(parents=True, exist_ok=True)
        h, w = self.current_frame.shape[:2]
        payload = {
            "source_points": self.points,
            "source_frame_size": [w, h],
            "output_size": list(self.transformer.output_size),
            "point_order": ["top_left", "top_right", "bottom_right", "bottom_left"]
        }
        self.calibration_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self.status_label.setText(f"Calibration saved: {self.calibration_path}")

    def update_frame(self):
        if not self.source.is_open() or not self.playing:
            self.render_current()
            return
        ok, frame = self.source.read()
        if not ok:
            if self.source.kind == "file":
                self.source.rewind()
                ok, frame = self.source.read()
            if not ok:
                self.playing = False
                self.play_button.setText("Play")
                return
        self.current_frame = cv2.resize(frame, (640, 360), interpolation=cv2.INTER_AREA)
        self.render_current()

    def render_current(self):
        if self.current_frame is None:
            return
        original = self.current_frame.copy()
        for i, point in enumerate(self.points):
            p = (int(point[0]), int(point[1]))
            cv2.circle(original, p, 6, (0, 255, 0), -1)
            cv2.putText(original, str(i + 1), (p[0] + 8, p[1] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        if len(self.points) >= 2:
            cv2.polylines(original, [np.array(self.points, np.int32)],
                          len(self.points) == 4, (0, 255, 255), 2)
        self.original_view.show_frame(original)

        bird = self.transformer.transform(self.current_frame)
        if bird is None:
            placeholder = np.zeros((360, 640, 3), dtype=np.uint8)
            cv2.putText(placeholder, "Select 4 points on the road",
                        (95, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 220, 255), 2)
            self.bev_view.show_frame(placeholder)
        else:
            self.bev_view.show_frame(bird)

    def closeEvent(self, event):
        self.timer.stop()
        self.source.release()
        event.accept()
