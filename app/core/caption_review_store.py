
import json
import math

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4


class CaptionReviewStore:
    """Store human-reviewed photograph caption evaluations."""

    SCHEMA_VERSION = 1

    def __init__(self, directory):
        self.directory = Path(directory)

        self.directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.file_path = (
            self.directory / "caption_reviews.json"
        )

    def load(self):
        """Load previously saved evaluation records."""

        if not self.file_path.exists():
            return []

        with self.file_path.open(
            "r", encoding="utf-8"
        ) as file:
            records = json.load(file)

        if not isinstance(records, list):
            raise ValueError(
                "Invalid caption review storage format."
            )

        if any(
            not isinstance(record, dict)
            for record in records
        ):
            raise ValueError(
                "Invalid caption review record."
            )

        return records

    @staticmethod
    def validate_text(value, field, allow_empty=False):

        if not isinstance(value, str):
            raise ValueError(
                f"{field} must be a string."
            )

        if not allow_empty and not value.strip():
            raise ValueError(
                f"{field} cannot be empty."
            )

        return value

    @staticmethod
    def validate_rating(value, field):

        if type(value) is not int or not 1 <= value <= 5:
            raise ValueError(
                f"{field} must be an integer from 1 to 5."
            )

        return value

    def add(
        self,
        result,
        corrected_caption,
        correctness,
        completeness,
        reviewer_comments="",
        *,
        model_id,
    ):
        """Validate and save one human evaluation."""

        if not isinstance(result, dict):
            raise ValueError(
                "Caption result must be a dictionary."
            )

        required_fields = {
            "image",
            "caption",
            "device",
            "inference_seconds",
            "image_metadata",
            "review_status",
        }

        missing_fields = required_fields - result.keys()

        if missing_fields:
            raise ValueError(
                "Missing caption result fields: "
                + ", ".join(sorted(missing_fields))
            )

        image_name = self.validate_text(
            result["image"],
            "Image filename",
        )

        original_caption = self.validate_text(
            result["caption"],
            "Original caption",
        )

        corrected_caption = self.validate_text(
            corrected_caption,
            "Corrected caption",
        ).strip()

        reviewer_comments = self.validate_text(
            reviewer_comments,
            "Reviewer comments",
            allow_empty=True,
        ).strip()

        model_id = self.validate_text(
            model_id,
            "Model identifier",
        )

        correctness = self.validate_rating(
            correctness,
            "Correctness",
        )

        completeness = self.validate_rating(
            completeness,
            "Completeness",
        )

        device = result["device"]

        if device not in ("cpu", "cuda"):
            raise ValueError(
                "Unsupported inference device."
            )

        inference_seconds = result["inference_seconds"]

        if (
            type(inference_seconds) not in (int, float)
            or not math.isfinite(inference_seconds)
            or inference_seconds < 0
        ):
            raise ValueError(
                "Invalid inference duration."
            )

        metadata = result["image_metadata"]

        if not isinstance(metadata, dict):
            raise ValueError(
                "Invalid photograph metadata."
            )

        if metadata.get("validation_status") != "passed":
            raise ValueError(
                "Photograph validation must have passed."
            )

        if metadata.get("filename") != image_name:
            raise ValueError(
                "Photograph metadata filename mismatch."
            )

        if result["review_status"] != "unverified":
            raise ValueError(
                "Expected an unverified AI caption."
            )

        record = {
            "schema_version": self.SCHEMA_VERSION,
            "id": uuid4().hex,
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(timespec="seconds"),
            "image": image_name,
            "model": model_id,
            "original_caption": original_caption,
            "corrected_caption": corrected_caption,
            "correctness": correctness,
            "completeness": completeness,
            "reviewer_comments": reviewer_comments,
            "device": device,
            "inference_seconds": round(
                inference_seconds, 4
            ),
            "image_metadata": deepcopy(metadata),
            "review_status": "human_reviewed",
            "caption_changed": (
                original_caption != corrected_caption
            ),
        }

        records = self.load()
        records.append(record)

        self._save(records)

        return record

    def _save(self, records):
        """Replace storage only after a successful write."""

        temp_path = None

        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.directory,
                prefix="caption_reviews_",
                suffix=".tmp",
                delete=False,
            ) as file:

                temp_path = Path(file.name)

                json.dump(
                    records,
                    file,
                    indent=4,
                    ensure_ascii=False,
                    allow_nan=False,
                )

            temp_path.replace(self.file_path)

        finally:
            if (
                temp_path is not None
                and temp_path.exists()
            ):
                temp_path.unlink()
