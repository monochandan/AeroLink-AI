import csv
import io
import json
import math
import os
import tempfile

from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

from app.core.research_statistics import ResearchStatistics


class ResearchExporter:
    """Export saved human-reviewed photograph evaluations."""

    SCHEMA_VERSION = 1

    DISCLAIMER = (
        "These results contain subjective human evaluations "
        "of selected photographs. They do not establish "
        "general model accuracy or operational reliability."
    )

    RECORD_FIELDS = (
        "schema_version",
        "id",
        "created_at",
        "image",
        "model",
        "original_caption",
        "corrected_caption",
        "correctness",
        "completeness",
        "reviewer_comments",
        "device",
        "inference_seconds",
        "image_metadata",
        "review_status",
        "caption_changed",
    )

    METADATA_FIELDS = (
        "file_size_bytes",
        "filename",
        "format",
        "height",
        "megapixels",
        "mode",
        "validation_status",
        "width",
    )

    CSV_FIELDS = tuple(
        field for field in RECORD_FIELDS
        if field != "image_metadata"
    ) + ("research_disclaimer",)

    @staticmethod
    def _filename(value):

        if not isinstance(value, str):
            raise ValueError("Invalid photograph filename.")

        name = PureWindowsPath(value).name

        if (
            not name
            or not name.strip()
            or name in (".", "..")
            or ":" in name
            or any(ord(character) < 32 for character in name)
        ):
            raise ValueError("Invalid photograph filename.")

        return name

    @staticmethod
    def _timestamp():

        return datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        )

    @classmethod
    def validate_records(cls, records):

        if not isinstance(records, list) or not records:
            raise ValueError(
                "No saved evaluations available for export."
            )

        ResearchStatistics.validate_records(records)

        for record in records:

            missing = set(cls.RECORD_FIELDS) - record.keys()

            if missing:
                raise ValueError(
                    f"Missing export fields: {sorted(missing)}"
                )

            if record["review_status"] != "human_reviewed":
                raise ValueError(
                    "Only human-reviewed records can be exported."
                )

            for field in (
                "id",
                "created_at",
                "image",
                "model",
                "original_caption",
                "corrected_caption",
                "device",
            ):

                value = record[field]

                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"Invalid text field: {field}"
                    )

            if not isinstance(record["reviewer_comments"], str):
                raise ValueError("Invalid reviewer comments.")

            try:
                timestamp = datetime.fromisoformat(
                    record["created_at"]
                )
            except ValueError as exc:
                raise ValueError(
                    "Invalid evaluation timestamp."
                ) from exc

            if timestamp.tzinfo is None:
                raise ValueError(
                    "Evaluation timestamp must include a timezone."
                )

            if type(record["caption_changed"]) is not bool:
                raise ValueError("Invalid caption change flag.")

            expected_change = (
                record["original_caption"]
                != record["corrected_caption"]
            )

            if record["caption_changed"] != expected_change:
                raise ValueError(
                    "Inconsistent caption change flag."
                )

            metadata = record["image_metadata"]

            if not isinstance(metadata, dict):
                raise ValueError("Invalid photograph metadata.")

            missing_metadata = (
                set(cls.METADATA_FIELDS) - metadata.keys()
            )

            if missing_metadata:
                raise ValueError(
                    "Incomplete photograph metadata."
                )

            for field in (
                "file_size_bytes",
                "height",
                "width",
            ):

                value = metadata[field]

                if type(value) is not int or value <= 0:
                    raise ValueError(
                        f"Invalid metadata field: {field}"
                    )

            megapixels = metadata["megapixels"]

            if (
                type(megapixels) not in (int, float)
                or not math.isfinite(megapixels)
                or megapixels < 0
            ):
                raise ValueError("Invalid megapixel value.")

            for field in (
                "filename",
                "format",
                "mode",
                "validation_status",
            ):

                value = metadata[field]

                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"Invalid metadata field: {field}"
                    )

            if metadata["validation_status"] != "passed":
                raise ValueError(
                    "Photograph validation must have passed."
                )

            if cls._filename(record["image"]) != cls._filename(
                metadata["filename"]
            ):
                raise ValueError(
                    "Inconsistent photograph filenames."
                )

            if metadata["format"] not in (
                "JPEG", "PNG", "WEBP"
            ):
                raise ValueError(
                    "Unsupported photograph format."
                )

            if metadata["mode"] not in (
                "1", "L", "LA", "P", "PA",
                "RGB", "RGBA", "RGBX",
                "CMYK", "YCbCr", "LAB", "HSV",
                "I", "F", "I;16", "I;16L",
                "I;16B", "I;16N", "RGBa", "La",
            ):
                raise ValueError(
                    "Unsupported photograph color mode."
                )

    @classmethod
    def prepare_records(cls, records):

        cls.validate_records(records)

        prepared = []

        for record in records:

            item = {
                field: record[field]
                for field in cls.RECORD_FIELDS
            }

            item["image"] = cls._filename(record["image"])

            metadata = {
                field: record["image_metadata"][field]
                for field in cls.METADATA_FIELDS
            }

            metadata["filename"] = cls._filename(
                metadata["filename"]
            )

            item["image_metadata"] = metadata

            prepared.append(item)

        return prepared

    @staticmethod
    def _sanitize_csv_cell(value):

        if not isinstance(value, str):
            return value

        stripped = value

        while stripped and (
            stripped[0].isspace()
            or ord(stripped[0]) < 32
            or stripped[0] in ("\ufeff", "\u200b")
        ):
            stripped = stripped[1:]

        if (
            value.startswith(("\t", "\r", "\n"))
            or stripped.startswith(
                ("=", "+", "-", "@", "＝", "＋", "－", "＠")
            )
        ):
            return "'" + value

        return value

    @staticmethod
    def _safe_write(destination, content, extension):

        destination = Path(destination).expanduser()

        if destination.suffix.lower() != extension:
            raise ValueError(
                f"Expected a {extension} export destination."
            )

        if destination.exists() or destination.is_symlink():
            raise FileExistsError(
                f"Destination already exists: {destination}"
            )

        if not destination.parent.is_dir():
            raise FileNotFoundError(
                "Export destination directory does not exist."
            )

        temporary_path = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=destination.parent,
                prefix=".aerolink_export_",
                suffix=".tmp",
                delete=False,
            ) as temporary:

                temporary_path = Path(temporary.name)

                temporary.write(content)
                temporary.flush()

                os.fsync(temporary.fileno())

            # Publish the completed file without overwriting
            # an existing destination.
            os.link(temporary_path, destination)

        finally:

            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

        return destination

    @classmethod
    def export_json(cls, records, destination):

        prepared = cls.prepare_records(records)

        payload = {
            "export_schema_version": cls.SCHEMA_VERSION,
            "exported_at": cls._timestamp(),
            "export_type": "human_reviewed_evaluations",
            "disclaimer": cls.DISCLAIMER,
            "statistics": ResearchStatistics.summarize(
                prepared
            ),
            "records": prepared,
        }

        content = json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            indent=2,
        )

        return cls._safe_write(
            destination,
            (content + "\n").encode("utf-8"),
            ".json",
        )

    @classmethod
    def export_csv(cls, records, destination):

        prepared = cls.prepare_records(records)

        buffer = io.StringIO(newline="")

        writer = csv.DictWriter(
            buffer,
            fieldnames=cls.CSV_FIELDS,
            quoting=csv.QUOTE_ALL,
        )

        writer.writeheader()

        for record in prepared:

            row = {
                field: cls._sanitize_csv_cell(record[field])
                for field in cls.CSV_FIELDS
                if field != "research_disclaimer"
            }

            row["research_disclaimer"] = cls.DISCLAIMER

            writer.writerow(row)

        # UTF-8 BOM improves compatibility with Excel.
        content = buffer.getvalue().encode("utf-8-sig")

        return cls._safe_write(
            destination,
            content,
            ".csv",
        )

    @classmethod
    def export_summary(cls, records, destination):

        prepared = cls.prepare_records(records)

        statistics = ResearchStatistics.summarize(
            prepared
        )

        lines = [
            "AEROLINK AI - RESEARCH EVALUATION SUMMARY",
            "=" * 48,
            "",
            f"Exported at: {cls._timestamp()}",
            f"Saved evaluations: {len(prepared)}",
            "",
            "AI MODELS",
            "-" * 48,
        ]

        models = sorted({
            record["model"] for record in prepared
        })

        lines.extend(models)

        lines.extend([
            "",
            "PROCESSING DEVICES",
            "-" * 48,
        ])

        devices = sorted({
            record["device"] for record in prepared
        })

        lines.extend(devices)

        lines.extend([
            "",
            "DESCRIPTIVE STATISTICS",
            "-" * 48,
            json.dumps(
                statistics,
                ensure_ascii=False,
                allow_nan=False,
                indent=2,
            ),
            "",
            "RESEARCH LIMITATIONS",
            "-" * 48,
            cls.DISCLAIMER,
            "",
            "END OF RESEARCH SUMMARY",
            "",
        ])

        return cls._safe_write(
            destination,
            "\n".join(lines).encode("utf-8"),
            ".txt",
        )
