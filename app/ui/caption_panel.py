
from pathlib import Path
from copy import deepcopy

from app.core.caption_review_store import CaptionReviewStore
from app.ui.caption_review_dialog import CaptionReviewDialog
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QTextEdit,
    QFileDialog,
    QVBoxLayout,
    QHBoxLayout,
    QDialog,
)


class CaptionWorker(QThread):

    completed = Signal(dict)
    failed = Signal(str)

    def __init__(self, captioner, image_path, parent=None):
        super().__init__(parent)
        self.captioner = captioner
        self.image_path = image_path



    def run(self):
        try:
            result = self.captioner.generate_caption(
                self.image_path
            )
            self.completed.emit(result)

        except Exception as error:
            self.failed.emit(str(error))


class CaptionPanel(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("AeroLink AI - Photograph Review")
        self.resize(800, 700)

        self.image_path = None
        self.captioner = None
        self.worker = None
        self.current_result = None
        self.review_saved = False

        self.review_directory = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "research_results"
        )

        self.init_ui()

    def init_ui(self):

        layout = QVBoxLayout(self)

        title = QLabel("AI Photograph Review")
        title.setStyleSheet(
            "font-size: 22px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )
        layout.addWidget(title)

        notice = QLabel(
            "Experimental AI descriptions may contain errors. "
            "Review and correct the text manually."
        )
        notice.setWordWrap(True)
        layout.addWidget(notice)

        self.image_label = QLabel("Select an ordinary photograph")
        self.image_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.image_label.setMinimumHeight(280)
        layout.addWidget(self.image_label, 1)

        controls = QHBoxLayout()

        self.select_button = QPushButton("Select Photograph")
        self.generate_button = QPushButton("Generate Caption")
        self.generate_button.setEnabled(False)

        controls.addWidget(self.select_button)
        controls.addWidget(self.generate_button)

        layout.addLayout(controls)

        layout.addWidget(QLabel("AI-generated draft (editable)"))

        self.caption_text = QTextEdit()
        self.caption_text.setMaximumHeight(100)
        layout.addWidget(self.caption_text)

        self.review_button = QPushButton(
            "Review & Evaluate Caption"
        )

        self.review_button.setEnabled(False)

        layout.addWidget(self.review_button)

        self.review_button.clicked.connect(
            self.open_review_dialog
        )


        self.status_label = QLabel("Status: Ready")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.close_button = QPushButton("Close")
        layout.addWidget(self.close_button)

        self.select_button.clicked.connect(self.select_image)
        self.generate_button.clicked.connect(self.generate_caption)
        self.close_button.clicked.connect(self.reject)

    def select_image(self):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Photograph",
            str(Path.home()),
            "Images (*.jpg *.jpeg *.png *.webp)"
        )

        if not path:
            return

        pixmap = QPixmap(path)

        if pixmap.isNull():
            self.status_label.setText(
                "Status: Unable to open image."
            )
            return

        self.image_path = path

        self.image_label.setPixmap(
            pixmap.scaled(
                700,
                320,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        )

        self.current_result = None
        self.review_saved = False

        self.caption_text.setReadOnly(False)
        self.caption_text.clear()

        self.review_button.setEnabled(False)
        self.generate_button.setEnabled(True)

        self.status_label.setText(
            f"Selected: {Path(path).name}"
        )

    def generate_caption(self):

        if not self.image_path:
            return

        if self.worker and self.worker.isRunning():
            return

        try:
            if self.captioner is None:
                from app.vision.image_captioner import ImageCaptioner
                self.captioner = ImageCaptioner()

        except Exception as error:
            self.status_label.setText(str(error))
            return

        self.select_button.setEnabled(False)
        self.generate_button.setEnabled(False)
        self.close_button.setEnabled(False)

        self.current_result = None
        self.review_saved = False

        self.review_button.setEnabled(False)
        self.caption_text.setReadOnly(False)

        self.caption_text.clear()
        self.status_label.setText("Status: Generating caption...")

        self.worker = CaptionWorker(
            self.captioner,
            self.image_path,
            self
        )

        self.worker.completed.connect(self.show_result)
        self.worker.failed.connect(self.show_error)
        self.worker.finished.connect(self.restore_controls)

        self.worker.start()

    def show_result(self, result):

        self.current_result = deepcopy(result)
        self.review_saved = False

        self.caption_text.setPlainText(
            result["caption"]
        )

        self.status_label.setText(
            f"Device: {result['device']} | "
            f"Inference: {result['inference_seconds']:.3f}s | "
            "Unverified AI draft"
        )

    def show_error(self, message):
        self.status_label.setText(f"Error: {message}")

    def restore_controls(self):

        self.select_button.setEnabled(True)
        self.generate_button.setEnabled(True)
        self.close_button.setEnabled(True)

        self.review_button.setEnabled(
            self.current_result is not None
            and not self.review_saved
        )


    def open_review_dialog(self):

        if self.current_result is None:
            return

        if self.review_saved:
            return

        if self.worker and self.worker.isRunning():
            return

        try:

            store = CaptionReviewStore(
                self.review_directory
            )

            dialog = CaptionReviewDialog(
                result=self.current_result,
                corrected_caption=(
                    self.caption_text.toPlainText()
                ),
                store=store,
                model_id=self.captioner.MODEL_ID,
                parent=self,
            )

            outcome = dialog.exec()

        except (OSError, ValueError, TypeError) as error:

            self.status_label.setText(
                f"Review error: {error}"
            )

            return

        if (
            outcome == QDialog.DialogCode.Accepted
            and dialog.saved_record is not None
        ):

            record = dialog.saved_record

            self.review_saved = True

            self.caption_text.setPlainText(
                record["corrected_caption"]
            )

            self.caption_text.setReadOnly(True)

            self.review_button.setEnabled(False)

            self.status_label.setText(
                "Human evaluation saved | "
                f"Correctness: {record['correctness']}/5 | "
                f"Completeness: {record['completeness']}/5"
            )


    def reject(self):
        if self.worker and self.worker.isRunning():
            return

        super().reject()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            event.ignore()
        else:
            super().closeEvent(event)
