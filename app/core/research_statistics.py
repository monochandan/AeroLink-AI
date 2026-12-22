"""Read-only statistics for human-reviewed photograph captions."""

import math

from collections import Counter
from statistics import mean, median


class ResearchStatistics:
    """Calculate descriptive caption evaluation statistics."""

    SCHEMA_VERSION = 1

    REQUIRED_FIELDS = {
        "schema_version",
        "id",
        "image",
        "model",
        "correctness",
        "completeness",
        "inference_seconds",
        "device",
        "caption_changed",
        "review_status",
    }

    @classmethod
    def validate_records(cls, records):
        """Validate fields required for statistical analysis."""

        if not isinstance(records, list):
            raise ValueError(
                "Evaluation records must be a list."
            )

        seen_ids = set()

        for index, record in enumerate(records):

            prefix = f"Record {index + 1}"

            if not isinstance(record, dict):
                raise ValueError(
                    f"{prefix}: expected a dictionary."
                )

            missing = cls.REQUIRED_FIELDS - record.keys()

            if missing:
                raise ValueError(
                    f"{prefix}: missing fields: "
                    + ", ".join(sorted(missing))
                )

            version = record["schema_version"]

            if (
                type(version) is not int
                or version != cls.SCHEMA_VERSION
            ):
                raise ValueError(
                    f"{prefix}: unsupported schema version."
                )

            for field in ("id", "image", "model"):

                value = record[field]

                if (
                    not isinstance(value, str)
                    or not value.strip()
                ):
                    raise ValueError(
                        f"{prefix}: invalid {field}."
                    )

            record_id = record["id"]

            if record_id in seen_ids:
                raise ValueError(
                    f"{prefix}: duplicate evaluation ID."
                )

            seen_ids.add(record_id)

            for field in (
                "correctness",
                "completeness",
            ):

                value = record[field]

                if (
                    type(value) is not int
                    or not 1 <= value <= 5
                ):
                    raise ValueError(
                        f"{prefix}: invalid {field} rating."
                    )

            duration = record["inference_seconds"]

            if (
                type(duration) not in (int, float)
                or duration < 0
            ):
                raise ValueError(
                    f"{prefix}: invalid inference duration."
                )

            try:
                valid_duration = math.isfinite(
                    duration * 1000.0
                )
            except OverflowError:
                valid_duration = False

            if not valid_duration:
                raise ValueError(
                    f"{prefix}: non-finite inference duration."
                )

            if record["device"] not in ("cpu", "cuda"):
                raise ValueError(
                    f"{prefix}: unsupported inference device."
                )

            if type(record["caption_changed"]) is not bool:
                raise ValueError(
                    f"{prefix}: invalid caption change flag."
                )

            if record["review_status"] != "human_reviewed":
                raise ValueError(
                    f"{prefix}: evaluation is not human-reviewed."
                )

    @staticmethod
    def summarize_values(values, precision=3):
        """Calculate descriptive statistics."""

        if not values:
            return {
                "count": 0,
                "mean": None,
                "median": None,
                "minimum": None,
                "maximum": None,
            }

        return {
            "count": len(values),
            "mean": round(mean(values), precision),
            "median": round(median(values), precision),
            "minimum": round(min(values), precision),
            "maximum": round(max(values), precision),
        }

    @staticmethod
    def rating_distribution(values):
        """Count each possible rating."""

        counts = Counter(values)

        return {
            str(rating): counts.get(rating, 0)
            for rating in range(1, 6)
        }

    @classmethod
    def summarize(cls, records):
        """Return JSON-compatible descriptive statistics."""

        cls.validate_records(records)

        total = len(records)

        correctness = [
            record["correctness"]
            for record in records
        ]

        completeness = [
            record["completeness"]
            for record in records
        ]

        durations_ms = [
            record["inference_seconds"] * 1000.0
            for record in records
        ]

        changed = sum(
            record["caption_changed"]
            for record in records
        )

        model_counts = Counter(
            record["model"]
            for record in records
        )

        device_counts = Counter(
            record["device"]
            for record in records
        )

        unique_filenames = {
            record["image"]
            for record in records
        }

        return {
            "schema_version": cls.SCHEMA_VERSION,
            "statistics_type": "descriptive",
            "total_evaluations": total,
            "distinct_image_filenames": len(
                unique_filenames
            ),
            "correctness": cls.summarize_values(
                correctness
            ),
            "completeness": cls.summarize_values(
                completeness
            ),
            "inference_duration_ms": cls.summarize_values(
                durations_ms
            ),
            "caption_changes": {
                "changed": changed,
                "unchanged": total - changed,
                "changed_percent": (
                    round(changed / total * 100, 2)
                    if total
                    else None
                ),
            },
            "correctness_distribution": (
                cls.rating_distribution(correctness)
            ),
            "completeness_distribution": (
                cls.rating_distribution(completeness)
            ),
            "model_counts": dict(
                sorted(model_counts.items())
            ),
            "device_counts": {
                "cpu": device_counts.get("cpu", 0),
                "cuda": device_counts.get("cuda", 0),
            },
        }
