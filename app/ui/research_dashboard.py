"""Read-only desktop dashboard for photograph caption evaluations."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.caption_review_store import CaptionReviewStore
from app.core.research_statistics import ResearchStatistics
from app.core.research_exporter import ResearchExporter

from PySide6.QtWidgets import (
    QFileDialog,
    QInputDialog,
    QMessageBox,
)

from app.ui.research_charts_widget import ResearchChartsWidget
from app.ui.research_table_widget import ResearchTableWidget


class ResearchDashboard(QDialog):
    """Display descriptive statistics from saved human evaluations."""

    def __init__(
        self,
        review_directory=None,
        parent=None,
    ):

        super().__init__(parent)

        if review_directory is None:

            review_directory = (
                Path(__file__).resolve().parents[2]
                / "assets"
                / "research_results"
            )

        self.review_directory = Path(review_directory)

        self.records = []
        self.statistics = None
        self.metric_labels = {}

        self.setWindowTitle(
            "AeroLink AI - Research Evaluation Dashboard"
        )

        self.resize(900, 750)
        self.setMinimumSize(500, 400)

        self.build_ui()
        self.refresh_data()

    def build_ui(self):
        """Create a scrollable dashboard with a fixed footer."""

        root_layout = QVBoxLayout(self)

        root_layout.setContentsMargins(
            16, 16, 16, 16
        )

        root_layout.setSpacing(10)

        title = QLabel(
            "Research Evaluation Dashboard"
        )

        title.setWordWrap(True)

        title.setStyleSheet(
            "font-size: 22px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        root_layout.addWidget(title)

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

        self.content_layout = QVBoxLayout(
            self.scroll_content
        )

        self.content_layout.setContentsMargins(
            4, 4, 8, 4
        )

        self.content_layout.setSpacing(10)

        subtitle = QLabel(
            "Human-reviewed photograph captioning research"
        )

        subtitle.setWordWrap(True)

        subtitle.setStyleSheet(
            "color: #94a3b8;"
        )

        self.content_layout.addWidget(subtitle)

        notice = QLabel(
            "Read-only descriptive statistics. "
            "Human ratings do not establish general "
            "model accuracy. Inference measurements "
            "may vary by model and device."
        )

        notice.setWordWrap(True)

        notice.setStyleSheet(
            "color: #94a3b8;"
            "padding: 8px;"
        )

        self.content_layout.addWidget(notice)

        self.summary_grid = QGridLayout()

        self.summary_grid.setSpacing(10)

        self.summary_grid.setColumnStretch(0, 1)
        self.summary_grid.setColumnStretch(1, 1)

        metrics = [
            ("total", "Total evaluations"),
            ("distinct", "Distinct filenames"),
            ("correctness", "Mean correctness"),
            ("completeness", "Mean completeness"),
            ("duration", "Mean inference duration"),
            ("changes", "Edited captions"),
        ]

        for index, (key, label) in enumerate(metrics):

            card = self.create_metric_card(
                key, label
            )

            self.summary_grid.addWidget(
                card,
                index // 2,
                index % 2,
            )

        self.content_layout.addLayout(
            self.summary_grid
        )

        self.duration_label = (
            self.create_detail_section(
                "Inference measurements"
            )
        )

        self.configuration_label = (
            self.create_detail_section(
                "Research configuration"
            )
        )

        self.content_layout.addStretch(1)

        self.scroll_area.setWidget(
            self.scroll_content
        )

        self.tabs = QTabWidget(self)
        self.tabs.setAccessibleName(
            "Research evaluation dashboard sections"
        )

        self.tabs.addTab(
            self.scroll_area,
            "Overview",
        )

        self.charts_widget = ResearchChartsWidget()

        self.charts_scroll = QScrollArea()

        self.charts_scroll.setWidgetResizable(True)

        self.charts_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.charts_scroll.setWidget(
            self.charts_widget
        )

        self.tabs.addTab(
            self.charts_scroll,
            "Visualizations",
        )

        self.table_widget = ResearchTableWidget()

        self.history_scroll = QScrollArea()

        self.history_scroll.setWidgetResizable(True)

        self.history_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.history_scroll.setWidget(
            self.table_widget
        )

        self.tabs.addTab(
            self.history_scroll,
            "Evaluation History",
        )

        root_layout.addWidget(
            self.tabs, 1
        )

        self.status_label = QLabel(
            "Loading evaluation records..."
        )

        self.status_label.setWordWrap(True)

        self.status_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        root_layout.addWidget(
            self.status_label
        )

        footer = QHBoxLayout()

        self.refresh_button = QPushButton(
            "Refresh"
        )

        self.export_button = QPushButton(
            "Export Results"
        )

        self.export_button.setEnabled(False)

        self.export_button.setToolTip(
            "Export saved human-reviewed evaluations "
            "to a local JSON, CSV or TXT file."
        )

        self.export_button.clicked.connect(
            self.export_results
        )

        self.close_button = QPushButton(
            "Close"
        )

        self.refresh_button.clicked.connect(
            self.refresh_data
        )

        self.close_button.clicked.connect(
            self.accept
        )

        footer.addWidget(
            self.refresh_button
        )

        footer.addWidget(
            self.export_button
        )

        footer.addStretch(1)

        footer.addWidget(
            self.close_button
        )

        root_layout.addLayout(footer)
        self.refresh_button.setToolTip(
            "Reload saved human evaluation records."
        )

        self.setStyleSheet("""
            QDialog, QWidget {
                background-color: #101923;
                color: #e2e8f0;
                font-family: Segoe UI;
                font-size: 14px;
            }

            QFrame#metricCard,
            QFrame#detailCard {
                background-color: #1c2b3a;
                border: 1px solid #334155;
                border-radius: 8px;
            }

            QFrame#metricCard QLabel,
            QFrame#detailCard QLabel {
                background-color: transparent;
                border: none;
            }

            QPushButton {
                background-color: #263241;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 8px 18px;
            }

            QTabWidget::pane {
                border: 1px solid #334155;
                border-radius: 6px;
            }

            QTabBar::tab {
                background-color: #1c2b3a;
                color: #94a3b8;
                padding: 10px 14px;
                border: 1px solid #334155;
            }

            QTabBar::tab:selected {
                background-color: #263241;
                color: #62d9b4;
            }

            QTabBar::tab:hover {
                color: #e2e8f0;
            }

            QPushButton:hover {
                background-color: #334155;
                border-color: #62d9b4;
            }

            QPushButton:disabled {
                color: #64748b;
            }

            QPushButton:focus {
                border: 2px solid #62d9b4;
            }

            QTabBar::tab:focus {
                border-color: #62d9b4;
            }

            QTableWidget:focus, QPlainTextEdit:focus {
                border-color: #62d9b4;
            }
        """)

    def create_metric_card(self, key, title):
        """Create one reusable summary card."""

        frame = QFrame()

        frame.setObjectName(
            "metricCard"
        )

        layout = QVBoxLayout(frame)

        layout.setContentsMargins(
            12, 12, 12, 12
        )

        label = QLabel(title)

        label.setWordWrap(True)

        label.setStyleSheet(
            "color: #94a3b8;"
        )

        value = QLabel("--")

        value.setWordWrap(True)

        value.setTextFormat(
            Qt.TextFormat.PlainText
        )

        value.setStyleSheet(
            "font-size: 24px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(label)
        layout.addWidget(value)

        self.metric_labels[key] = value

        return frame

    def create_detail_section(self, title):
        """Create a read-only detail section."""

        frame = QFrame()

        frame.setObjectName(
            "detailCard"
        )

        layout = QVBoxLayout(frame)

        heading = QLabel(title)

        heading.setStyleSheet(
            "font-size: 17px;"
            "font-weight: bold;"
        )

        detail = QLabel("--")

        detail.setWordWrap(True)

        detail.setTextFormat(
            Qt.TextFormat.PlainText
        )

        detail.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        layout.addWidget(heading)
        layout.addWidget(detail)

        self.content_layout.addWidget(
            frame
        )

        return detail

    @staticmethod
    def format_rating(value):

        if value is None:
            return "--"

        return f"{value:.2f} / 5"

    @staticmethod
    def format_duration(value):

        if value is None:
            return "--"

        return f"{value:.1f} ms"

    def clear_results(self):
        """Remove previous results after a loading error."""

        self.records = []
        self.statistics = None

        for label in self.metric_labels.values():

            label.setText("--")

        self.duration_label.setText("--")

        self.configuration_label.setText("--")

        self.charts_widget.clear_results(
            "No valid evaluation data available."
        )

        self.table_widget.clear_results(
            "No valid evaluation data available."
        )

    def refresh_data(self):
        """Reload and validate saved evaluations."""

        self.refresh_button.setEnabled(False)
        self.export_button.setEnabled(False)

        try:

            if self.review_directory.exists():

                store = CaptionReviewStore(
                    self.review_directory
                )

                records = store.load()

            else:

                records = []

            statistics = (
                ResearchStatistics.summarize(
                    records
                )
            )

            self.records = records

            self.statistics = statistics

            self.display_statistics()

            self.charts_widget.show_results(
                self.records
            )

            self.table_widget.show_results(
                self.records
            )

        except (
            OSError,
            ValueError,
            TypeError,
            OverflowError,
        ) as error:

            self.clear_results()

            self.status_label.setText(
                f"Unable to load evaluation records: {error}"
            )

            self.status_label.setStyleSheet(
                "color: #fbbf24;"
            )

        finally:

            self.refresh_button.setEnabled(True)
            self.update_export_availability()

    def update_export_availability(self):
        """Enable export only for valid reviewed records."""

        try:
            ResearchExporter.validate_records(self.records)

        except (ValueError, TypeError, KeyError, OverflowError):
            self.export_button.setEnabled(False)

        else:
            self.export_button.setEnabled(True)

    def export_results(self):
        """Export explicitly selected local research data."""

        from datetime import datetime

        try:
            ResearchExporter.validate_records(self.records)

        except (ValueError, TypeError, KeyError, OverflowError):

            self.export_button.setEnabled(False)

            QMessageBox.warning(
                self,
                "Export Unavailable",
                "No valid human-reviewed evaluations "
                "are available for export.",
            )

            return

        formats = {
            "JSON - Complete evaluation records": (
                ".json",
                "JSON files (*.json)",
                ResearchExporter.export_json,
            ),
            "CSV - Spreadsheet analysis": (
                ".csv",
                "CSV files (*.csv)",
                ResearchExporter.export_csv,
            ),
            "TXT - Research summary": (
                ".txt",
                "Text files (*.txt)",
                ResearchExporter.export_summary,
            ),
        }

        self.export_button.setEnabled(False)
        self.refresh_button.setEnabled(False)

        try:

            selected, accepted = QInputDialog.getItem(
                self,
                "Export Research Results",
                "Select an export format:",
                list(formats),
                0,
                False,
            )

            if not accepted:
                return

            extension, file_filter, export_method = (
                formats[selected]
            )

            answer = QMessageBox.question(
                self,
                "Confirm Local Export",
                f"Export {len(self.records)} saved "
                "human-reviewed evaluation(s)?\n\n"
                "Exported files may contain personal "
                "information. Files are not automatically "
                "anonymized.\n\n"
                "Choose a trusted local destination. "
                "Files outside the default export folder "
                "may not be protected by Git ignore rules.",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

            export_directory = (
                self.review_directory / "exports"
            )

            export_directory.mkdir(
                parents=True,
                exist_ok=True,
            )

            timestamp = datetime.now().strftime(
                "%Y%m%d_%H%M%S_%f"
            )

            suggested_path = export_directory / (
                f"aerolink_evaluations_{timestamp}"
                f"{extension}"
            )

            filename, _ = QFileDialog.getSaveFileName(
                self,
                "Save Research Export",
                str(suggested_path),
                file_filter,
                options=(
                    QFileDialog.Option.DontConfirmOverwrite
                ),
            )

            if not filename:
                return

            destination = Path(filename)

            if not destination.suffix:
                destination = destination.with_suffix(
                    extension
                )

            saved_path = export_method(
                self.records,
                destination,
            )

            QMessageBox.information(
                self,
                "Export Completed",
                "Research results exported successfully.\n\n"
                f"Format: {extension.upper()[1:]}\n"
                f"Evaluations: {len(self.records)}\n"
                f"File: {saved_path.name}",
            )

        except FileExistsError:

            QMessageBox.warning(
                self,
                "Export Destination Exists",
                "The selected file already exists. "
                "Choose a different filename. "
                "Existing files are never overwritten.",
            )

        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            OverflowError,
        ):

            QMessageBox.warning(
                self,
                "Export Failed",
                "The export could not be completed. "
                "Check the selected filename, destination "
                "permissions and filesystem compatibility.",
            )

        finally:

            self.refresh_button.setEnabled(True)
            self.update_export_availability()

    def display_statistics(self):
        """Render validated descriptive statistics."""

        stats = self.statistics

        total = stats["total_evaluations"]

        self.metric_labels["total"].setText(
            str(total)
        )

        self.metric_labels["distinct"].setText(
            str(stats["distinct_image_filenames"])
        )

        self.metric_labels["correctness"].setText(
            self.format_rating(
                stats["correctness"]["mean"]
            )
        )

        self.metric_labels["completeness"].setText(
            self.format_rating(
                stats["completeness"]["mean"]
            )
        )

        duration = stats["inference_duration_ms"]

        self.metric_labels["duration"].setText(
            self.format_duration(
                duration["mean"]
            )
        )

        changed = stats["caption_changes"]["changed"]

        self.metric_labels["changes"].setText(
            f"{changed} / {total}"
            if total
            else "--"
        )

        self.duration_label.setText(
            "Minimum: "
            + self.format_duration(duration["minimum"])
            + "\nMedian: "
            + self.format_duration(duration["median"])
            + "\nMaximum: "
            + self.format_duration(duration["maximum"])
        )

        models = stats["model_counts"]

        model_lines = [
            f"{model}: {count} evaluation(s)"
            for model, count in models.items()
        ]

        devices = stats["device_counts"]

        configuration = (
            "Models:\n"
            + (
                "\n".join(model_lines)
                if model_lines
                else "No recorded models."
            )
            + "\n\n"
            + f"CUDA evaluations: {devices['cuda']}\n"
            + f"CPU evaluations: {devices['cpu']}"
        )

        self.configuration_label.setText(
            configuration
        )

        if total:

            self.status_label.setText(
                f"{total} evaluation record(s) loaded."
            )

            self.status_label.setStyleSheet(
                "color: #62d9b4;"
            )

        else:

            self.status_label.setText(
                "No human evaluation records available."
            )

            self.status_label.setStyleSheet(
                "color: #94a3b8;"
            )
