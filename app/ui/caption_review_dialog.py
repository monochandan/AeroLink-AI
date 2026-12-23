
from copy import deepcopy

from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QTextEdit,
    QComboBox,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
)


class CaptionReviewDialog(QDialog):
    """Collect human evaluations of ordinary photograph captions."""

    def __init__(
        self,
        result,
        corrected_caption,
        store,
        model_id,
        parent=None,
    ):
        super().__init__(parent)

        self.result = deepcopy(result)
        self.initial_caption = corrected_caption
        self.store = store
        self.model_id = model_id
        self.saved_record = None

        self.setWindowTitle(
            "AeroLink AI - Human Caption Review"
        )

        self.resize(750, 650)
        self.setMinimumSize(550, 500)

        self.init_ui()

    def init_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Human Caption Review")

        title.setStyleSheet(
            "font-size: 22px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(title)

        image_label = QLabel(
            f"Photograph: {self.result['image']}"
        )

        image_label.setWordWrap(True)
        layout.addWidget(image_label)

        notice = QLabel(
            "Evaluate the original AI caption, not the "
            "corrected version. Ratings are subjective "
            "human assessments."
        )

        notice.setWordWrap(True)
        layout.addWidget(notice)

        layout.addWidget(
            QLabel("Original AI caption (read only)")
        )

        self.original_text = QTextEdit()
        self.original_text.setAccessibleName("Original AI caption")

        self.original_text.setPlainText(
            self.result["caption"]
        )

        self.original_text.setReadOnly(True)
        self.original_text.setMaximumHeight(90)

        layout.addWidget(self.original_text)

        layout.addWidget(
            QLabel("Human-corrected caption")
        )

        self.corrected_text = QTextEdit()
        self.corrected_text.setAccessibleName("Human-corrected caption")

        self.corrected_text.setPlainText(
            self.initial_caption
        )

        self.corrected_text.setMaximumHeight(100)

        layout.addWidget(self.corrected_text)

        ratings_layout = QHBoxLayout()

        correctness_layout = QVBoxLayout()

        correctness_layout.addWidget(
            QLabel("Original caption correctness")
        )

        self.correctness_combo = QComboBox()
        self.correctness_combo.setAccessibleName("Original caption correctness")

        self.correctness_combo.addItem(
            "Select correctness rating", None
        )

        correctness_options = [
            (1, "1 - Incorrect or misleading"),
            (2, "2 - Mostly incorrect"),
            (3, "3 - Partially correct"),
            (4, "4 - Minor inaccuracies"),
            (5, "5 - Fully correct"),
        ]

        for value, description in correctness_options:

            self.correctness_combo.addItem(
                description, value
            )

        correctness_layout.addWidget(
            self.correctness_combo
        )

        completeness_layout = QVBoxLayout()

        completeness_layout.addWidget(
            QLabel("Original caption completeness")
        )

        self.completeness_combo = QComboBox()
        self.completeness_combo.setAccessibleName("Original caption completeness")

        self.completeness_combo.addItem(
            "Select completeness rating", None
        )

        completeness_options = [
            (1, "1 - Main subject missing"),
            (2, "2 - Very limited"),
            (3, "3 - Important details omitted"),
            (4, "4 - Minor details omitted"),
            (5, "5 - Comprehensive"),
        ]

        for value, description in completeness_options:

            self.completeness_combo.addItem(
                description, value
            )

        completeness_layout.addWidget(
            self.completeness_combo
        )

        ratings_layout.addLayout(
            correctness_layout
        )

        ratings_layout.addLayout(
            completeness_layout
        )

        layout.addLayout(ratings_layout)

        layout.addWidget(
            QLabel("Reviewer comments (optional)")
        )

        self.comments_text = QTextEdit()
        self.comments_text.setAccessibleName("Reviewer comments")

        self.comments_text.setPlaceholderText(
            "Describe inaccuracies, missing details "
            "or reasons for correcting the caption."
        )

        layout.addWidget(self.comments_text, 1)

        self.status_label = QLabel(
            "Select both ratings before saving."
        )

        self.status_label.setWordWrap(True)

        layout.addWidget(self.status_label)

        controls = QHBoxLayout()

        self.cancel_button = QPushButton("Cancel")

        self.save_button = QPushButton(
            "Save Evaluation"
        )

        self.save_button.setEnabled(False)

        controls.addWidget(self.cancel_button)
        controls.addWidget(self.save_button)
        self.save_button.setToolTip(
            "Save the corrected caption and both human ratings."
        )

        layout.addLayout(controls)

        self.cancel_button.clicked.connect(
            self.reject
        )

        self.save_button.clicked.connect(
            self.save_review
        )

        self.correctness_combo.currentIndexChanged.connect(
            self.update_save_state
        )

        self.completeness_combo.currentIndexChanged.connect(
            self.update_save_state
        )

        self.corrected_text.textChanged.connect(
            self.update_save_state
        )

        self.update_save_state()

    def update_save_state(self, *args):

        valid = (
            self.correctness_combo.currentData()
            is not None
            and self.completeness_combo.currentData()
            is not None
            and bool(
                self.corrected_text.toPlainText().strip()
            )
            and self.saved_record is None
        )

        self.save_button.setEnabled(valid)

        if valid:

            self.status_label.setText(
                "Evaluation ready to save."
            )

        else:

            self.status_label.setText(
                "A nonempty caption and both ratings "
                "are required."
            )

    def save_review(self):

        if self.saved_record is not None:
            return

        if not self.save_button.isEnabled():
            return

        self.save_button.setEnabled(False)

        try:

            self.saved_record = self.store.add(
                result=self.result,
                corrected_caption=(
                    self.corrected_text.toPlainText()
                ),
                correctness=(
                    self.correctness_combo.currentData()
                ),
                completeness=(
                    self.completeness_combo.currentData()
                ),
                reviewer_comments=(
                    self.comments_text.toPlainText()
                ),
                model_id=self.model_id,
            )

        except (OSError, ValueError, TypeError) as error:

            QMessageBox.warning(
                self,
                "Unable to save evaluation",
                str(error),
            )

            self.update_save_state()
            return

        self.accept()
