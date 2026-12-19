
import json
from pathlib import Path
from datetime import datetime
from uuid import uuid4


class AnnotationStore:

    def __init__(self, directory):

        self.directory = Path(directory)
        self.directory.mkdir(
            parents=True, exist_ok=True
        )

        self.file_path = (
            self.directory / "annotations.json"
        )

    def load(self):

        if not self.file_path.exists():
            return []

        with self.file_path.open(
            "r", encoding="utf-8"
        ) as file:

            return json.load(file)

    def add(self, video_name, timestamp, note):

        annotations = self.load()

        annotation = {
            "id": uuid4().hex,
            "video": video_name,
            "timestamp_seconds": round(timestamp, 3),
            "note": note,
            "created_at": datetime.now().isoformat(
                timespec="seconds"
            ),
        }

        annotations.append(annotation)

        temp_path = self.file_path.with_suffix(".tmp")

        with temp_path.open(
            "w", encoding="utf-8"
        ) as file:

            json.dump(
                annotations,
                file,
                indent=4,
                ensure_ascii=False
            )

        temp_path.replace(self.file_path)

        return annotation
