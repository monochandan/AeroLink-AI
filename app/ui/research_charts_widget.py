"""Native charts for human-reviewed photograph evaluations."""

import math

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtCharts import (
    QBarCategoryAxis,
    QBarSeries,
    QBarSet,
    QChart,
    QChartView,
    QValueAxis,
)
from PySide6.QtWidgets import (
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.core.research_statistics import ResearchStatistics


class ResearchChartsWidget(QWidget):
    """Display descriptive evaluation charts."""

    MAX_DURATION_RECORDS = 10

    def __init__(self, parent=None):

        super().__init__(parent)

        self.rating_view = None
        self.duration_view = None

        self.build_ui()
        self.clear_results()

    def build_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        heading = QLabel("Research Visualizations")

        heading.setStyleSheet(
            "font-size: 18px;"
            "font-weight: bold;"
            "color: #62d9b4;"
        )

        layout.addWidget(heading)

        self.notice_label = QLabel()

        self.notice_label.setWordWrap(True)

        self.notice_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.notice_label.setStyleSheet(
            "color: #94a3b8;"
        )

        layout.addWidget(self.notice_label)

        self.rating_view = self.create_chart_view()

        self.duration_view = self.create_chart_view()
        self.rating_view.setAccessibleName(
            "Human rating distribution chart"
        )
        self.duration_view.setAccessibleName(
            "Recorded inference duration chart"
        )

        layout.addWidget(self.rating_view)
        layout.addWidget(self.duration_view)

        self.duration_notice = QLabel()

        self.duration_notice.setWordWrap(True)

        self.duration_notice.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.duration_notice.setStyleSheet(
            "color: #94a3b8;"
        )

        layout.addWidget(self.duration_notice)

    @staticmethod
    def create_chart_view():

        view = QChartView()

        view.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        view.setMinimumHeight(260)

        view.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred,
        )

        return view

    @staticmethod
    def create_chart(title):

        chart = QChart()

        chart.setTheme(
            QChart.ChartTheme.ChartThemeDark
        )

        chart.setTitle(title)

        chart.setBackgroundBrush(
            QColor("#1c2b3a")
        )

        chart.setAnimationOptions(
            QChart.AnimationOption.NoAnimation
        )

        chart.legend().setAlignment(
            Qt.AlignmentFlag.AlignBottom
        )

        return chart

    @staticmethod
    def replace_chart(view, chart):
        """Replace a chart and release its previous instance."""

        previous = view.chart()

        view.setChart(chart)

        if previous is not None:

            previous.deleteLater()

    def clear_results(self, message=None):
        """Clear stale chart data."""

        self.notice_label.setText(
            message
            or "No evaluation data available for visualization."
        )

        self.duration_notice.clear()

        self.replace_chart(
            self.rating_view,
            self.create_chart("Human rating distribution"),
        )

        self.replace_chart(
            self.duration_view,
            self.create_chart("Recorded inference duration"),
        )

        self.rating_view.hide()
        self.duration_view.hide()

    def show_results(self, records):
        """Validate records and display their descriptive charts."""

        self.clear_results()

        statistics = ResearchStatistics.summarize(
            records
        )

        total = statistics["total_evaluations"]

        if total == 0:
            return

        self.notice_label.setText(
            f"Rating distributions include all {total} "
            "human evaluation record(s). "
            "These are subjective ratings, not measured "
            "model accuracy."
        )

        rating_chart = self.build_rating_chart(
            statistics
        )

        duration_chart = self.build_duration_chart(
            records
        )

        self.replace_chart(
            self.rating_view,
            rating_chart,
        )

        self.replace_chart(
            self.duration_view,
            duration_chart,
        )

        self.rating_view.show()
        self.duration_view.show()

    def build_rating_chart(self, statistics):

        chart = self.create_chart(
            "Human rating distribution"
        )

        correctness = QBarSet("Correctness")

        correctness.setColor(
            QColor("#62d9b4")
        )

        completeness = QBarSet("Completeness")

        completeness.setColor(
            QColor("#60a5fa")
        )

        categories = [
            str(rating)
            for rating in range(1, 6)
        ]

        correctness.append([
            statistics["correctness_distribution"][rating]
            for rating in categories
        ])

        completeness.append([
            statistics["completeness_distribution"][rating]
            for rating in categories
        ])

        series = QBarSeries()

        series.append(correctness)
        series.append(completeness)

        chart.addSeries(series)

        axis_x = QBarCategoryAxis()

        axis_x.append(categories)

        axis_x.setTitleText(
            "Human rating (1-5)"
        )

        axis_y = QValueAxis()

        maximum_count = max(
            list(
                statistics["correctness_distribution"].values()
            )
            + list(
                statistics["completeness_distribution"].values()
            )
        )

        step = max(
            1,
            math.ceil(maximum_count / 5),
        )

        upper = max(
            1,
            math.ceil(maximum_count / step),
        ) * step

        axis_y.setRange(0, upper)

        axis_y.setTickCount(
            upper // step + 1
        )

        axis_y.setLabelFormat("%.0f")

        axis_y.setTitleText(
            "Evaluation count"
        )

        chart.addAxis(
            axis_x,
            Qt.AlignmentFlag.AlignBottom,
        )

        chart.addAxis(
            axis_y,
            Qt.AlignmentFlag.AlignLeft,
        )

        series.attachAxis(axis_x)
        series.attachAxis(axis_y)

        return chart

    def build_duration_chart(self, records):

        chart = self.create_chart(
            "Recorded inference duration"
        )

        selected = records[
            -self.MAX_DURATION_RECORDS:
        ]

        first_number = (
            len(records) - len(selected) + 1
        )

        categories = [
            f"R{number}"
            for number in range(
                first_number,
                len(records) + 1,
            )
        ]

        durations = [
            record["inference_seconds"] * 1000.0
            for record in selected
        ]

        duration_set = QBarSet(
            "Inference duration (ms)"
        )

        duration_set.setColor(
            QColor("#60a5fa")
        )

        duration_set.append(durations)

        series = QBarSeries()

        series.append(duration_set)

        chart.addSeries(series)

        axis_x = QBarCategoryAxis()

        axis_x.append(categories)

        axis_x.setTitleText(
            "Evaluation record number"
        )

        axis_y = QValueAxis()

        maximum = max(durations)

        axis_y.setRange(
            0,
            max(1.0, maximum),
        )

        axis_y.setTickCount(5)

        axis_y.setLabelFormat("%.1f")

        axis_y.setTitleText(
            "Duration (ms)"
        )

        chart.addAxis(
            axis_x,
            Qt.AlignmentFlag.AlignBottom,
        )

        chart.addAxis(
            axis_y,
            Qt.AlignmentFlag.AlignLeft,
        )

        series.attachAxis(axis_x)
        series.attachAxis(axis_y)

        mapping = [
            f"{category}: {record['image']} "
            f"({record['device'].upper()}, "
            f"{duration:.1f} ms)"
            for category, record, duration in zip(
                categories,
                selected,
                durations,
            )
        ]

        self.duration_notice.setText(
            f"Showing the last {len(selected)} of "
            f"{len(records)} stored evaluation record(s), "
            "in storage order.\n"
            + "\n".join(mapping)
            + "\nDurations may differ by model and device."
        )

        return chart
