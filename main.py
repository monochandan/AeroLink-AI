
import sys
from app.ui.annotation_panel import AnnotationPanel
from app.ui.caption_panel import CaptionPanel
from app.ui.transcription_panel import TranscriptionPanel
from app.ui.research_dashboard import ResearchDashboard
from PySide6.QtWidgets import (
    QApplication, # Manages the desktop application lifecycle
    QMainWindow, # Creates the main application window
    QWidget, # Provides a container for UI components
    QPushButton,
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

        self.setWindowTitle("AeroLink AI - V0.5")
        self.resize(1280, 850)
        self.setMinimumSize(900, 650)

        self.init_ui()

    def init_ui(self):

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(20, 15, 20, 15)
        layout.setSpacing(10)

        title = QLabel("AeroLink AI")

        title.setStyleSheet("""
            font-size: 30px;
            font-weight: bold;
            color: #62d9b4;
        """)

        subtitle = QLabel(
            "AI-Assisted Visual Review & Speech Transcription"
            " | Research Prototype V0.5"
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
        media_layout.setSpacing(12)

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
        ai_title = QLabel("AI Research Tools")

        ai_title.setStyleSheet(
            "font-size: 18px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(ai_title)

        ai_tools_layout = QHBoxLayout()

        self.caption_button = QPushButton(
            "AI Photograph Review"
        )

        self.transcription_button = QPushButton(
            "AI Speech Transcription"
        )

        self.caption_button.clicked.connect(
            self.open_caption_panel
        )

        self.transcription_button.clicked.connect(
            self.open_transcription_panel
        )

        ai_tools_layout.addWidget(self.caption_button)
        ai_tools_layout.addWidget(self.transcription_button)

        self.research_dashboard_button = QPushButton(
            "Research Dashboard"
        )

        self.research_dashboard_button.clicked.connect(
            self.open_research_dashboard
        )

        ai_tools_layout.addWidget(
            self.research_dashboard_button
        )

        self.caption_button.setToolTip(
            "Review an ordinary photograph using local AI."
        )

        self.transcription_button.setToolTip(
            "Record dictation or transcribe a local WAV file."
        )

        self.research_dashboard_button.setToolTip(
            "Inspect human-reviewed AI evaluation results."
        )

        layout.addLayout(ai_tools_layout)
        ######################################################

        self.log_toggle = QPushButton("Hide System Log")
        self.log_toggle.setCheckable(True)
        self.log_toggle.setChecked(True)

        self.log_toggle.setToolTip(
            "Show or hide application event messages."
        )

        layout.addWidget(self.log_toggle)

        self.system_log = QTextEdit()
        self.system_log.setReadOnly(True)
        self.system_log.setMaximumHeight(90)

        layout.addWidget(self.system_log)

        self.log_toggle.toggled.connect(
            self.toggle_system_log
        )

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

            QPushButton:disabled {
                background-color: #18232e;
                color: #78889a;
                border-color: #293747;
            }

            QPushButton:focus {
                border: 2px solid #62d9b4;
            }

            QPushButton:checked {
                background-color: #304454;
            }

            QComboBox:focus, QTextEdit:focus {
                border-color: #62d9b4;
            }

            QComboBox, QTextEdit {
                background-color: #1c2b3a;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px;
            }

            QScrollBar:vertical {
                background: #101923;
                width: 12px;
                margin: 0px;
            }

            QScrollBar::handle:vertical {
                background: #475569;
                min-height: 28px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical:hover {
                background: #64748b;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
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

    def open_transcription_panel(self):

        dialog = TranscriptionPanel(self)

        self.add_log(
            "AI speech transcription opened."
        )

        dialog.exec()

        self.add_log(
            "AI speech transcription closed."
        )

    def toggle_system_log(self, visible):
        """Show or hide the system log without clearing it."""

        self.system_log.setVisible(visible)

        self.log_toggle.setText(
            "Hide System Log" if visible
            else "Show System Log"
        )

    def add_log(self, message):

        timestamp = datetime.now().strftime("%H:%M:%S")

        self.system_log.append(
            f"[{timestamp}] {message}"
        )

    def open_caption_panel(self):

        dialog = CaptionPanel(self)

        self.add_log(
            "AI photograph review opened."
        )

        dialog.exec()

        self.add_log(
            "AI photograph review closed."
        )

    def open_research_dashboard(self):
        """Open the read-only research evaluation dashboard."""

        self.add_log(
            "Opening research dashboard."
        )

        try:

            dashboard = ResearchDashboard(
                parent=self
            )

            try:

                dashboard.exec()

            finally:

                dashboard.deleteLater()

        except Exception as error:

            self.add_log(
                f"Research dashboard error: {error}"
            )

        else:

            self.add_log(
                "Research dashboard closed."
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
