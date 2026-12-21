
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from app.vision.image_quality import ImageQualityAnalyzer


class ImageQualityWorker(QThread):
    """Run ordinary photograph assessment outside the GUI thread."""

    completed = Signal(dict)

    failed = Signal(str)

    def __init__(self, image_path, parent=None):

        super().__init__(parent)

        self.image_path = Path(image_path)

    def run(self):

        try:

            result = ImageQualityAnalyzer.assess(
                self.image_path
            )

            self.completed.emit(result)

        except Exception as error:

            self.failed.emit(str(error))
