
import sys
from app.ui.annotation_panel import AnnotationPanel
from PySide6.QtWidgets import (
    QApplication, # Manages the desktop application lifecycle
    QMainWindow, # Creates the main application window
    QWidget, # Provides a container for UI components
    QLabel, # Displays text and, later, video frames
    QVBoxLayout, # Arranges components vertically
    QTextEdit,
    QHBoxLayout,
)
from PySide6.QtCore import Qt
from pathlib import Path
from datetime import datetime

# from PySide6.QtWidgets import (
#     QApplication,
#     QMainWindow,
#     QWidget,
#     QLabel,
#     QTextEdit,
#     QVBoxLayout,
# )

from app.ui.video_player import VideoPlayer
from app.ui.webcam_preview import WebcamPreview

BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "assets" / "videos"

CAPTURE_DIR = BASE_DIR / "assets" / "captures"

ANNOTATION_DIR = BASE_DIR / "assets" / "annotations"


class AeroLinkApp(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("AeroLink AI - V0.2")
        self.resize(1280, 850)
        self.setMinimumSize(900, 650)

        self.init_ui()

    def init_ui(self):

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(20, 15, 20, 15)

        title = QLabel("AeroLink AI")

        title.setStyleSheet("""
            font-size: 30px;
            font-weight: bold;
            color: #62d9b4;
        """)

        subtitle = QLabel(
            "Multimodal Visual Intelligence | V0.2"
            " | Recorded Emergency Footage"
        )

        subtitle.setStyleSheet(
            "color: #94a3b8; font-size: 14px;"
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # self.video_player = VideoPlayer(VIDEO_DIR)

        # layout.addWidget(self.video_player, 1)

        # replaced by this when i have added webcam_preview.py
        self.video_player = VideoPlayer(VIDEO_DIR)

        self.webcam_preview = WebcamPreview(
            camera_index=0
        )

        media_layout = QHBoxLayout()

        media_layout.addWidget(self.video_player, 3)
        media_layout.addWidget(self.webcam_preview, 2)

        layout.addLayout(media_layout, 1)

        self.annotation_panel = AnnotationPanel(
            video_player=self.video_player,
            annotation_directory=ANNOTATION_DIR,
            capture_directory=CAPTURE_DIR
        )

        layout.addWidget(self.annotation_panel)

        ######################################################

        log_title = QLabel("System Log")
        layout.addWidget(log_title)

        self.system_log = QTextEdit()
        self.system_log.setReadOnly(True)
        self.system_log.setMaximumHeight(120)

        layout.addWidget(self.system_log)

        self.video_player.status_changed.connect(
            self.add_log
        )

        # Connect webcam status messages.
        self.webcam_preview.status_changed.connect(
            self.add_log
        )
        self.annotation_panel.status_changed.connect(
            self.add_log
        )

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #101923;
                color: #e2e8f0;
                font-family: Segoe UI;
                font-size: 14px;
            }

            QPushButton {
                background-color: #263241;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 8px 18px;
            }

            QPushButton:hover {
                background-color: #334155;
                border-color: #62d9b4;
            }

            QComboBox, QTextEdit {
                background-color: #1c2b3a;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px;
            }

            QProgressBar {
                background-color: #263241;
                border: none;
                border-radius: 5px;
                text-align: center;
                min-height: 16px;
            }

            QProgressBar::chunk {
                background-color: #26866a;
                border-radius: 5px;
            }
        """)

        self.add_log("Application initialized.")

        count = self.video_player.video_selector.count()

        self.add_log(f"{count} video files detected.")

    def add_log(self, message):

        timestamp = datetime.now().strftime("%H:%M:%S")

        self.system_log.append(
            f"[{timestamp}] {message}"
        )

    def closeEvent(self, event):

        self.video_player.release()
        self.webcam_preview.release()

        event.accept()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = AeroLinkApp()
    window.show()

    sys.exit(app.exec())
