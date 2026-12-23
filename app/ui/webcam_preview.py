
import cv2

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QSizePolicy,
)


class WebcamPreview(QWidget):

    status_changed = Signal(str)

    def __init__(self, camera_index=0):
        super().__init__()

        self.camera_index = camera_index
        self.capture = None

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)

        self.init_ui()

    def init_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        title = QLabel("Live Webcam Preview")
        title.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        layout.addWidget(title)

        self.camera_label = QLabel("Camera is stopped")

        self.camera_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.camera_label.setMinimumSize(280, 180)

        self.camera_label.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Ignored,
        )

        self.camera_label.setStyleSheet(
            "background-color: #080e15;"
            "border-radius: 8px;"
        )

        layout.addWidget(self.camera_label, 1)

        self.status_label = QLabel("Camera: Offline")
        self.status_label.setStyleSheet(
            "color: #94a3b8;"
        )

        layout.addWidget(self.status_label)

        controls = QHBoxLayout()

        self.start_button = QPushButton("Start Camera")
        self.stop_button = QPushButton("Stop Camera")

        self.start_button.setToolTip(
            "Activate the local webcam preview."
        )

        self.stop_button.setToolTip(
            "Stop the preview and release the camera."
        )

        self.stop_button.setEnabled(False)

        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)

        layout.addLayout(controls)

        self.start_button.clicked.connect(
            self.start_camera
        )

        self.stop_button.clicked.connect(
            self.stop_camera
        )

    def start_camera(self):

        if self.capture is not None:
            return

        self.capture = cv2.VideoCapture(
            self.camera_index,
            cv2.CAP_DSHOW
        )

        if not self.capture.isOpened():

            self.capture.release()
            self.capture = None

            self.status_label.setText(
                "Camera: Connection failed"
            )

            self.status_changed.emit(
                "Unable to connect to webcam."
            )

            return

        self.capture.set(
            cv2.CAP_PROP_FRAME_WIDTH, 640
        )

        self.capture.set(
            cv2.CAP_PROP_FRAME_HEIGHT, 480
        )

        self.capture.set(
            cv2.CAP_PROP_FPS, 30
        )

        self.timer.start(33)

        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

        self.status_label.setText(
            "Camera: Connected"
        )

        self.status_label.setStyleSheet(
            "color: #62d9b4;"
        )

        self.status_changed.emit(
            "Webcam connected successfully."
        )

    def update_frame(self):

        if self.capture is None:
            return

        success, frame = self.capture.read()

        if not success:

            self.stop_camera()

            self.status_changed.emit(
                "Webcam frame capture failed."
            )

            return

        frame = cv2.flip(frame, 1)

        frame = cv2.cvtColor(
            frame, cv2.COLOR_BGR2RGB
        )

        height, width, channels = frame.shape

        image = QImage(
            frame.data,
            width,
            height,
            frame.strides[0],
            QImage.Format.Format_RGB888,
        ).copy()

        pixmap = QPixmap.fromImage(image)

        pixmap = pixmap.scaled(
            self.camera_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.camera_label.setPixmap(pixmap)

    def stop_camera(self):

        self.timer.stop()

        if self.capture is not None:

            self.capture.release()
            self.capture = None

        self.camera_label.clear()
        self.camera_label.setText("Camera is stopped")

        self.status_label.setText("Camera: Offline")
        self.status_label.setStyleSheet(
            "color: #94a3b8;"
        )

        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

        self.status_changed.emit("Webcam stopped.")

    def release(self):

        self.timer.stop()

        if self.capture is not None:

            self.capture.release()
            self.capture = None
