
# Here - are the features of the VideoPlayer class:
# - Automatic detection of all six MP4 files.
# - Dropdown menu for video selection.
# - Play, pause and restart buttons.
# - Playback progress bar and timestamps.
# - Automatic looping option.
# - System status and event logs.
from pathlib import Path

import cv2

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QComboBox,
    QCheckBox,
    QProgressBar,
    QVBoxLayout,
    QHBoxLayout,
    QSizePolicy,
)


class VideoPlayer(QWidget):

    status_changed = Signal(str)

    def __init__(self, video_directory):
        super().__init__()

        self.video_directory = Path(video_directory)
        self.capture = None
        self.fps = 30
        self.total_frames = 0
        self.current_frame = None
        self.current_timestamp = 0.0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)

        self.init_ui()
        self.discover_videos()

    def init_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        title = QLabel("Recorded Video Review")
        title.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        layout.addWidget(title)

        self.video_selector = QComboBox()
        self.video_selector.setToolTip(
            "Select a local prerecorded video."
        )
        layout.addWidget(self.video_selector)

        self.video_label = QLabel("No video loaded")
        self.video_label.setMinimumSize(320, 180)
        self.video_label.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Ignored
        )
        self.video_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.video_label.setStyleSheet(
            "background-color: #080e15;"
            "border-radius: 8px;"
        )

        layout.addWidget(self.video_label, 1)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        layout.addWidget(self.progress)

        controls = QHBoxLayout()

        self.play_button = QPushButton("Play")
        self.pause_button = QPushButton("Pause")
        self.restart_button = QPushButton("Restart")
        self.loop_checkbox = QCheckBox("Loop")
        self.loop_checkbox.setChecked(True)

        self.play_button.setToolTip(
            "Start or resume video playback."
        )

        self.pause_button.setToolTip(
            "Pause playback at the current frame."
        )

        self.restart_button.setToolTip(
            "Restart playback from the beginning."
        )

        self.loop_checkbox.setToolTip(
            "Repeat playback when the video ends."
        )

        self.time_label = QLabel("00:00 / 00:00")

        controls.addWidget(self.play_button)
        controls.addWidget(self.pause_button)
        controls.addWidget(self.restart_button)
        controls.addWidget(self.loop_checkbox)
        controls.addStretch()
        controls.addWidget(self.time_label)

        layout.addLayout(controls)

        self.video_selector.currentIndexChanged.connect(
            self.load_video
        )

        self.play_button.clicked.connect(self.play)
        self.pause_button.clicked.connect(self.pause)
        self.restart_button.clicked.connect(self.restart)

    def discover_videos(self):

        videos = sorted(
            self.video_directory.glob("*.mp4")
        )

        self.video_selector.blockSignals(True)
        self.video_selector.clear()

        for video in videos:
            self.video_selector.addItem(
                video.name, str(video)
            )

        self.video_selector.blockSignals(False)

        self.status_changed.emit(
            f"{len(videos)} video files detected."
        )

        if videos:
            self.load_video(0)
        else:
            self.video_label.setText(
                "No MP4 files found."
            )

    def load_video(self, index):

        self.timer.stop()

        self.current_frame = None
        self.current_timestamp = 0.0
        self.video_label.clear()
        self.progress.setValue(0)
        self.time_label.setText("00:00 / 00:00")

        if self.capture is not None:
            self.capture.release()

        path = self.video_selector.itemData(index)

        if not path:
            return

        self.capture = cv2.VideoCapture(path)

        if not self.capture.isOpened():
            self.video_label.setText("Cannot open video.")
            self.status_changed.emit("Video loading failed.")
            return

        self.fps = (
            self.capture.get(cv2.CAP_PROP_FPS) or 30
        )

        self.total_frames = int(
            self.capture.get(cv2.CAP_PROP_FRAME_COUNT)
        )

        self.progress.setValue(0)

        self.status_changed.emit(
            f"Loaded: {Path(path).name}"
        )

        self.update_frame()

    def play(self):

        if self.capture and self.capture.isOpened():

            interval = max(1, round(1000 / self.fps))
            self.timer.start(interval)

            self.status_changed.emit("Video playing.")

    def pause(self):

        self.timer.stop()
        self.status_changed.emit("Video paused.")

    def restart(self):

        if self.capture and self.capture.isOpened():

            self.capture.set(
                cv2.CAP_PROP_POS_FRAMES, 0
            )

            self.update_frame()
            self.play()

    def update_frame(self):

        if not self.capture:
            return

        success, frame = self.capture.read()

        if not success:

            if self.loop_checkbox.isChecked() and self.timer.isActive():
                self.capture.set(
                    cv2.CAP_PROP_POS_FRAMES, 0
                )
            else:
                self.timer.stop()

            return

        self.current_frame = frame.copy()

        frame_position = self.capture.get(
            cv2.CAP_PROP_POS_FRAMES
        )

        self.current_timestamp = (
            max(0, frame_position - 1) / self.fps
        )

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
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.video_label.setPixmap(pixmap)

        current_frame = self.capture.get(
            cv2.CAP_PROP_POS_FRAMES
        )

        if self.total_frames > 0:

            percentage = int(
                current_frame / self.total_frames * 100
            )

            self.progress.setValue(
                min(100, percentage)
            )

        current_time = current_frame / self.fps
        total_time = self.total_frames / self.fps

        self.time_label.setText(
            f"{self.format_time(current_time)} / "
            f"{self.format_time(total_time)}"
        )

    @staticmethod
    def format_time(seconds):

        minutes, seconds = divmod(int(seconds), 60)

        return f"{minutes:02d}:{seconds:02d}"

    def get_current_video_name(self):

        return self.video_selector.currentText()


    def get_current_timestamp(self):

        return self.current_timestamp
    
    def release(self):

        self.timer.stop()

        if self.capture is not None:
            self.capture.release()
            self.capture = None
