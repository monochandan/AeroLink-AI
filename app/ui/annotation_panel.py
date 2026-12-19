
from pathlib import Path
from datetime import datetime
from uuid import uuid4

import cv2

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QWidget,
    QLabel,
    QTextEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
)

from app.core.annotation_store import AnnotationStore


class AnnotationPanel(QWidget):

    status_changed = Signal(str)

    def __init__(
        self,
        video_player,
        annotation_directory,
        capture_directory
    ):

        super().__init__()

        self.video_player = video_player

        self.store = AnnotationStore(
            annotation_directory
        )

        self.capture_directory = Path(
            capture_directory
        )

        self.capture_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        self.init_ui()

    def init_ui(self):

        layout = QVBoxLayout(self)

        title = QLabel("Scene Review & Annotation")

        title.setStyleSheet(
            "font-size: 18px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(title)

        self.note_input = QTextEdit()

        self.note_input.setPlaceholderText(
            "Enter your observation about the "
            "current video frame..."
        )

        self.note_input.setMaximumHeight(65)

        layout.addWidget(self.note_input)

        controls = QHBoxLayout()

        self.save_note_button = QPushButton(
            "Save Observation"
        )

        self.save_frame_button = QPushButton(
            "Save Frame"
        )

        self.review_button = QPushButton(
            "Review Observations"
        )

        controls.addWidget(self.save_note_button)
        controls.addWidget(self.save_frame_button)
        controls.addWidget(self.review_button)

        layout.addLayout(controls)

        self.save_note_button.clicked.connect(
            self.save_observation
        )

        self.save_frame_button.clicked.connect(
            self.save_frame
        )

        self.review_button.clicked.connect(
            self.review_observations
        )

    def save_observation(self):

        note = self.note_input.toPlainText().strip()

        if not note:

            self.status_changed.emit(
                "Please enter an observation."
            )

            return

        if self.video_player.current_frame is None:

            self.status_changed.emit(
                "No video frame available."
            )

            return

        video_name = (
            self.video_player.get_current_video_name()
        )

        timestamp = (
            self.video_player.get_current_timestamp()
        )

        try:

            self.store.add(
                video_name,
                timestamp,
                note
            )

        except (OSError, ValueError) as error:

            self.status_changed.emit(
                f"Unable to save observation: {error}"
            )

            return

        self.note_input.clear()

        self.status_changed.emit(
            f"Observation saved: {video_name} "
            f"at {timestamp:.2f}s"
        )

    def save_frame(self):

        frame = self.video_player.current_frame

        if frame is None:

            self.status_changed.emit(
                "No frame available to save."
            )

            return

        video_name = Path(
            self.video_player.get_current_video_name()
        ).stem

        timestamp = (
            self.video_player.get_current_timestamp()
        )

        unique_id = uuid4().hex[:8]

        filename = (
            f"{video_name}_"
            f"{timestamp:.2f}s_"
            f"{unique_id}.png"
        )

        path = self.capture_directory / filename

        try:

            success = cv2.imwrite(str(path), frame)

        except cv2.error as error:

            self.status_changed.emit(
                f"Frame saving failed: {error}"
            )

            return

        if success:

            self.status_changed.emit(
                f"Frame saved: {filename}"
            )

        else:

            self.status_changed.emit(
                "Frame saving failed."
            )

    def review_observations(self):

        try:

            annotations = self.store.load()

        except (OSError, ValueError) as error:

            self.status_changed.emit(
                f"Unable to load observations: {error}"
            )

            return

        if not annotations:

            QMessageBox.information(
                self,
                "Observations",
                "No observations saved yet."
            )

            return

        lines = []

        for item in annotations:

            lines.append(
                f"Video: {item['video']}\n"
                f"Time: {item['timestamp_seconds']:.2f}s\n"
                f"Note: {item['note']}\n"
                f"{'-' * 40}"
            )

        
        dialog = QDialog(self)

        dialog.setWindowTitle("Saved Observations")
        dialog.resize(750, 450)
        dialog.setMinimumSize(500, 300)

        layout = QVBoxLayout(dialog)

        title = QLabel(
            f"Saved Observations: {len(annotations)}"
        )

        title.setStyleSheet(
            "font-size: 20px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(title)

        details = QTextEdit()
        details.setReadOnly(True)

        details.setPlainText(
            "\n\n".join(lines)
        )

        layout.addWidget(details, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Close
        )

        buttons.rejected.connect(dialog.reject)

        layout.addWidget(buttons)

        dialog.exec()

