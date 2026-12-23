"""Read-only history table for photograph caption evaluations."""

from copy import deepcopy

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.research_statistics import ResearchStatistics


class ResearchTableWidget(QWidget):
    """Display saved evaluations without modifying their records."""

    HEADERS = (
        "Record",
        "Photograph",
        "Correctness",
        "Completeness",
        "Duration (ms)",
        "Device",
        "Edited",
    )

    DETAIL_FIELDS = (
        "created_at",
        "original_caption",
        "corrected_caption",
        "reviewer_comments",
    )

    def __init__(self, parent=None):

        super().__init__(parent)

        self.records = []

        self.build_ui()
        self.clear_results()

    def build_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        heading = QLabel("Evaluation History")

        heading.setStyleSheet(
            "font-size: 18px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(heading)

        self.status_label = QLabel()

        self.status_label.setWordWrap(True)

        self.status_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        layout.addWidget(self.status_label)

        self.table = QTableWidget()
        self.table.setAccessibleName(
            "Saved human caption evaluations"
        )

        self.table.setColumnCount(
            len(self.HEADERS)
        )

        self.table.setHorizontalHeaderLabels(
            self.HEADERS
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.setSortingEnabled(False)

        self.table.setAlternatingRowColors(True)

        self.table.verticalHeader().setVisible(False)

        self.table.setMinimumHeight(200)
        self.table.setMaximumHeight(420)

        self.table.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred,
        )

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        header.setStretchLastSection(False)

        widths = (
            65, 155, 110, 115, 115, 80, 75
        )

        for index, width in enumerate(widths):

            self.table.setColumnWidth(
                index, width
            )

        self.table.itemSelectionChanged.connect(
            self.show_selected_record
        )

        layout.addWidget(self.table)

        detail_heading = QLabel(
            "Selected Evaluation Details"
        )

        detail_heading.setStyleSheet(
            "font-size: 16px;"
            "font-weight: bold;"
        )

        layout.addWidget(detail_heading)

        self.detail_text = QPlainTextEdit()
        self.detail_text.setAccessibleName(
            "Selected evaluation details"
        )

        self.detail_text.setReadOnly(True)

        self.detail_text.setMinimumHeight(200)

        self.detail_text.setPlaceholderText(
            "Select an evaluation record."
        )

        layout.addWidget(self.detail_text)

        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #1c2b3a;
                alternate-background-color: #182431;
                color: #e2e8f0;
                gridline-color: #334155;
                border: 1px solid #334155;
                selection-background-color: #245c53;
                selection-color: #ffffff;
            }

            QHeaderView::section {
                background-color: #263241;
                color: #e2e8f0;
                padding: 6px;
                border: 1px solid #334155;
            }
        """)

        self.detail_text.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1c2b3a;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px;
            }
        """)

    def clear_results(self, message=None):
        """Remove previous records and selected details."""

        self.records = []

        self.table.blockSignals(True)

        try:

            self.table.clearSelection()
            self.table.clearContents()
            self.table.setRowCount(0)

        finally:

            self.table.blockSignals(False)

        self.detail_text.clear()

        self.status_label.setText(
            message
            or "No evaluation records available."
        )

    @classmethod
    def validate_details(cls, records):
        """Validate additional fields displayed by the table."""

        for index, record in enumerate(records):

            for field in cls.DETAIL_FIELDS:

                if field not in record:

                    raise ValueError(
                        f"Record {index + 1}: "
                        f"missing detail field {field}."
                    )

                if not isinstance(
                    record[field], str
                ):

                    raise ValueError(
                        f"Record {index + 1}: "
                        f"invalid detail field {field}."
                    )

    def show_results(self, records):
        """Populate the table using independent record copies."""

        self.clear_results()

        ResearchStatistics.validate_records(
            records
        )

        self.validate_details(records)

        if not records:
            return

        self.records = deepcopy(records)

        self.table.blockSignals(True)

        try:

            self.table.setRowCount(
                len(self.records)
            )

            for row, record in enumerate(
                self.records
            ):

                values = (
                    f"R{row + 1}",
                    record["image"],
                    f"{record['correctness']} / 5",
                    f"{record['completeness']} / 5",
                    f"{record['inference_seconds'] * 1000:.1f}",
                    record["device"].upper(),
                    (
                        "Yes"
                        if record["caption_changed"]
                        else "No"
                    ),
                )

                for column, value in enumerate(
                    values
                ):

                    item = QTableWidgetItem(value)

                    item.setFlags(
                        item.flags()
                        & ~Qt.ItemFlag.ItemIsEditable
                    )

                    item.setToolTip(value)

                    if column != 1:

                        item.setTextAlignment(
                            Qt.AlignmentFlag.AlignCenter
                        )

                    self.table.setItem(
                        row, column, item
                    )

        finally:

            self.table.blockSignals(False)

        self.status_label.setText(
            f"{len(self.records)} human-reviewed "
            "evaluation record(s). "
            "Select a row to inspect its details."
        )

        self.table.selectRow(0)

        self.show_selected_record()

    def show_selected_record(self):
        """Display details for the selected table row."""

        selected = (
            self.table.selectionModel()
            .selectedRows()
        )

        if not selected:

            self.detail_text.clear()
            return

        row = selected[0].row()

        if not 0 <= row < len(self.records):

            self.detail_text.clear()
            return

        record = self.records[row]

        details = [
            f"Record: R{row + 1}",
            f"Evaluation ID: {record['id']}",
            f"Photograph: {record['image']}",
            f"Created at: {record['created_at']}",
            f"Model: {record['model']}",
            f"Device: {record['device'].upper()}",
            f"Review status: {record['review_status']}",
            "",
            f"Correctness: {record['correctness']} / 5",
            f"Completeness: {record['completeness']} / 5",
            (
                "Inference duration: "
                f"{record['inference_seconds'] * 1000:.1f} ms"
            ),
            "",
            "ORIGINAL AI CAPTION",
            record["original_caption"],
            "",
            "HUMAN-REVIEWED CAPTION",
            record["corrected_caption"],
            "",
            "REVIEWER COMMENTS",
            record["reviewer_comments"] or "(No comments)",
        ]

        self.detail_text.setPlainText(
            "\n".join(details)
        )

        self.detail_text.moveCursor(
            self.detail_text.textCursor()
            .MoveOperation.Start
        )
