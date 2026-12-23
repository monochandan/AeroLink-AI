
from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QToolButton,
    QVBoxLayout,
    QGridLayout,
)


class ImageQualityWidget(QWidget):
    """Display experimental photograph quality measurements."""

    def __init__(self, parent=None):

        super().__init__(parent)

        self.init_ui()

        self.clear()

    def init_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.toggle_button = QToolButton()
        self.toggle_button.setAccessibleName(
            "Photograph quality assessment details"
        )
        self.toggle_button.setToolTip(
            "Expand or collapse experimental quality measurements."
        )

        self.toggle_button.setText(
            "Photograph Quality Assessment"
        )

        self.toggle_button.setCheckable(True)

        self.toggle_button.setChecked(False)

        self.toggle_button.setArrowType(
            Qt.ArrowType.RightArrow
        )

        self.toggle_button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )

        self.toggle_button.setStyleSheet(
            "font-size: 15px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(self.toggle_button)

        self.details_widget = QWidget()

        details_layout = QVBoxLayout(
            self.details_widget
        )

        details_layout.setContentsMargins(
            10, 5, 10, 5
        )

        self.summary_label = QLabel()

        self.summary_label.setWordWrap(True)

        details_layout.addWidget(
            self.summary_label
        )

        metrics_layout = QGridLayout()

        self.metric_labels = {}

        fields = [
            ("resolution", "Resolution"),
            ("edge_detail", "Edge detail"),
            ("brightness", "Brightness"),
            ("contrast", "Contrast"),
            ("dark_pixels", "Dark pixels"),
            ("bright_pixels", "Bright pixels"),
        ]

        for index, (key, title) in enumerate(fields):

            row = index // 2

            column = index % 2

            metric_widget = QWidget()

            metric_layout = QVBoxLayout(
                metric_widget
            )

            metric_layout.setContentsMargins(
                0, 0, 0, 0
            )

            title_label = QLabel(title)

            title_label.setStyleSheet(
                "color: #94a3b8;"
                "font-size: 12px;"
            )

            value_label = QLabel("--")

            value_label.setWordWrap(True)

            value_label.setStyleSheet(
                "font-weight: bold;"
                "font-size: 14px;"
            )

            metric_layout.addWidget(
                title_label
            )

            metric_layout.addWidget(
                value_label
            )

            self.metric_labels[key] = (
                value_label
            )

            metrics_layout.addWidget(
                metric_widget,
                row,
                column,
            )

        details_layout.addLayout(
            metrics_layout
        )

        self.advisory_label = QLabel()

        self.advisory_label.setWordWrap(True)

        self.advisory_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        details_layout.addWidget(
            self.advisory_label
        )

        notice = QLabel(
            "Experimental measurements only. "
            "They do not establish photograph "
            "suitability or AI caption accuracy."
        )

        notice.setWordWrap(True)

        notice.setStyleSheet(
            "color: #94a3b8;"
            "font-size: 11px;"
        )

        details_layout.addWidget(notice)

        layout.addWidget(
            self.details_widget
        )

        self.details_widget.setVisible(False)

        self.toggle_button.toggled.connect(
            self.toggle_details
        )

    def toggle_details(self, expanded):

        self.details_widget.setVisible(
            expanded
        )

        self.toggle_button.setArrowType(
            Qt.ArrowType.DownArrow
            if expanded
            else Qt.ArrowType.RightArrow
        )

    def clear(self):

        self.summary_label.setText(
            "No photograph assessment available."
        )

        for label in self.metric_labels.values():

            label.setText("--")

        self.advisory_label.clear()

    def show_pending(self):

        self.clear()

        self.summary_label.setText(
            "Assessing photograph quality..."
        )

    def show_error(self, message):

        self.clear()

        self.summary_label.setText(
            "Photograph assessment unavailable."
        )

        self.advisory_label.setText(
            str(message)
        )

        self.advisory_label.setStyleSheet(
            "color: #f0ad4e;"
        )

    def show_result(self, result):

        dimensions = result["dimensions"]

        metrics = result["metrics"]

        classes = result["classifications"]

        self.summary_label.setText(
            "Experimental assessment | "
            f"Method {result['method_version']} | "
            f"Device: {result['device'].upper()}"
        )

        self.metric_labels["resolution"].setText(
            f"{dimensions['width']} x "
            f"{dimensions['height']}\n"
            f"{dimensions['megapixels']:.3f} MP | "
            f"{classes['resolution'].capitalize()}"
        )

        self.metric_labels["edge_detail"].setText(
            f"{metrics['sharpness']:.3f}\n"
            f"{classes['edge_detail'].capitalize()}"
        )

        self.metric_labels["brightness"].setText(
            f"{metrics['brightness']:.3f} / 255\n"
            f"{classes['brightness'].capitalize()}"
        )

        self.metric_labels["contrast"].setText(
            f"{metrics['contrast']:.3f}\n"
            f"{classes['contrast'].capitalize()}"
        )

        self.metric_labels["dark_pixels"].setText(
            f"{metrics['dark_pixel_percent']:.3f}%"
        )

        self.metric_labels["bright_pixels"].setText(
            f"{metrics['bright_pixel_percent']:.3f}%"
        )

        advisories = result["advisories"]

        if advisories:

            self.advisory_label.setText(
                "Experimental advisories:\n"
                + "\n".join(
                    f"- {message}"
                    for message in advisories
                )
            )

            self.advisory_label.setStyleSheet(
                "color: #f0ad4e;"
            )

        else:

            self.advisory_label.setText(
                "No experimental advisories triggered."
            )

            self.advisory_label.setStyleSheet(
                "color: #94a3b8;"
            )
