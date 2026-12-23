
from pathlib import Path
from copy import deepcopy

from app.ui.image_quality_widget import ImageQualityWidget
from app.ui.image_quality_worker import ImageQualityWorker

from app.core.caption_review_store import CaptionReviewStore
from app.ui.caption_review_dialog import CaptionReviewDialog
from PySide6.QtCore import Qt, QThread, Signal

from PySide6.QtWidgets import (
    QScrollArea,
    QWidget,
    QSizePolicy,
)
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

        self.setMinimumSize(500, 400)

        self.image_path = None
        self.captioner = None
        self.worker = None
        self.quality_worker = None
        self.current_quality = None
        self.current_result = None
        self.review_saved = False

        self.review_directory = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "research_results"
        )

        self.init_ui()

    def init_ui(self):

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(10)

        self.scroll_area = QScrollArea(self)

        self.scroll_area.setWidgetResizable(True)

        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_area.setStyleSheet(
            "QScrollArea { border: none; }"
        )

        self.scroll_content = QWidget()

        layout = QVBoxLayout(self.scroll_content)
        layout.setContentsMargins(4, 4, 8, 4)
        layout.setSpacing(10)

        self.scroll_area.setWidget(
            self.scroll_content
        )

        root_layout.addWidget(
            self.scroll_area,
            1,
        )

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
        self.image_label.setMinimumHeight(200)

        self.image_label.setMaximumHeight(340)

        self.image_label.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred,
        )
        layout.addWidget(self.image_label, 1)

        controls = QHBoxLayout()

        self.select_button = QPushButton("Select Photograph")
        self.select_button.setToolTip(
            "Select a local JPEG, PNG or WebP photograph."
        )
        self.generate_button = QPushButton("Generate Caption")
        self.generate_button.setToolTip(
            "Generate an experimental local AI description."
        )
        self.generate_button.setEnabled(False)

        controls.addWidget(self.select_button)
        controls.addWidget(self.generate_button)

        layout.addLayout(controls)

        self.quality_widget = ImageQualityWidget(self)

        layout.addWidget(self.quality_widget)

        layout.addWidget(QLabel("AI-generated draft (editable)"))

        self.caption_text = QTextEdit()
        self.caption_text.setAccessibleName(
            "Editable AI photograph caption"
        )
        self.caption_text.setPlaceholderText(
            "The generated caption will appear here."
        )
        self.caption_text.setMaximumHeight(100)
        layout.addWidget(self.caption_text)

        self.review_button = QPushButton(
            "Review & Evaluate Caption"
        )

        self.review_button.setEnabled(False)

        layout.addWidget(self.review_button)
        self.review_button.setToolTip(
            "Correct and evaluate the original AI caption."
        )

        self.review_button.clicked.connect(
            self.open_review_dialog
        )


        self.status_label = QLabel("Status: Ready")
        self.status_label.setWordWrap(True)
        root_layout.addWidget(self.status_label)

        self.close_button = QPushButton("Close")
        root_layout.addWidget(self.close_button)

        self.select_button.clicked.connect(self.select_image)
        self.generate_button.clicked.connect(self.generate_caption)
        self.close_button.clicked.connect(self.reject)

    def is_processing(self):

        return bool(
            (self.worker and self.worker.isRunning())
            or (
                self.quality_worker
                and self.quality_worker.isRunning()
            )
        )

    def select_image(self):

        if self.is_processing():
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Photograph",
            str(Path.home()),
            "Images (*.jpg *.jpeg *.png *.webp)"
        )

        if not path:
            return

        self.image_path = None
        self.current_result = None
        self.current_quality = None
        self.review_saved = False

        self.image_label.clear()
        self.image_label.setText(
            "Assessing photograph..."
        )

        self.caption_text.setReadOnly(False)
        self.caption_text.clear()

        self.select_button.setEnabled(False)
        self.generate_button.setEnabled(False)
        self.review_button.setEnabled(False)
        self.close_button.setEnabled(False)

        self.quality_widget.show_pending()

        self.status_label.setText(
            f"Assessing: {Path(path).name}"
        )

        if self.quality_worker is not None:

            self.quality_worker.deleteLater()

        self.quality_worker = ImageQualityWorker(
            path,
            self,
        )

        self.quality_worker.completed.connect(
            self.show_quality_result
        )

        self.quality_worker.failed.connect(
            self.show_quality_error
        )

        self.quality_worker.finished.connect(
            self.restore_quality_controls
        )

        self.quality_worker.start()

    def show_quality_result(self, result):

        path = self.quality_worker.image_path

        pixmap = QPixmap(str(path))

        if pixmap.isNull():

            self.show_quality_error(
                "Unable to display validated photograph."
            )

            return

        self.image_path = str(path)

        self.current_quality = deepcopy(result)

        self.image_label.setPixmap(
            pixmap.scaled(
                700,
                320,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

        self.quality_widget.show_result(result)

        self.status_label.setText(
            f"Selected: {path.name} | "
            "Experimental quality assessment complete."
        )

    def show_quality_error(self, message):

        self.image_path = None
        self.current_quality = None
        self.current_result = None

        self.image_label.clear()

        self.image_label.setText(
            "Photograph unavailable"
        )

        self.quality_widget.show_error(message)

        self.generate_button.setEnabled(False)
        self.review_button.setEnabled(False)

        self.status_label.setText(
            f"Assessment error: {message}"
        )

    def restore_quality_controls(self):

        self.select_button.setEnabled(True)

        self.close_button.setEnabled(True)

        self.generate_button.setEnabled(
            self.image_path is not None
            and self.current_quality is not None
        )

        self.review_button.setEnabled(False)

    def generate_caption(self):

        if not self.image_path:
            return

        if self.current_quality is None:
            return

        if self.is_processing():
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

        if self.is_processing():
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
        if self.is_processing():
            return

        super().reject()

    def closeEvent(self, event):
        if self.is_processing():
            event.ignore()
        else:
            super().closeEvent(event)
