import csv
import json
import tempfile
import unittest

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from app.core.research_exporter import ResearchExporter


class TestResearchExporter(unittest.TestCase):

    def setUp(self):

        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)

        self.root = Path(self.temporary.name)
        self.exporter = ResearchExporter()

        self.records = [{
            "schema_version": 1,
            "id": "1234567890abcdef1234567890abcdef",
            "created_at": "2026-12-23T12:00:00+00:00",
            "image": "sample.jpg",
            "model": "Salesforce/blip-image-captioning-base",
            "original_caption": "A photograph of a cat.",
            "corrected_caption": "A photograph of a white cat.",
            "correctness": 4,
            "completeness": 5,
            "reviewer_comments": "Synthetic evaluation.",
            "device": "cuda",
            "inference_seconds": 0.4,
            "image_metadata": {
                "file_size_bytes": 10000,
                "filename": "sample.jpg",
                "format": "JPEG",
                "height": 480,
                "megapixels": 0.3072,
                "mode": "RGB",
                "validation_status": "passed",
                "width": 640,
            },
            "review_status": "human_reviewed",
            "caption_changed": True,
        }]

    # RECORD VALIDATION: 10 TESTS

    def test_01_valid_records(self):
        self.exporter.validate_records(self.records)

    def test_02_empty_records(self):
        with self.assertRaises(ValueError):
            self.exporter.validate_records([])

    def test_03_invalid_root_type(self):
        with self.assertRaises(ValueError):
            self.exporter.validate_records({})

    def test_04_missing_record_field(self):
        del self.records[0]["original_caption"]

        with self.assertRaises(ValueError):
            self.exporter.validate_records(self.records)

    def test_05_unreviewed_record(self):
        self.records[0]["review_status"] = "unverified"

        with self.assertRaises(ValueError):
            self.exporter.validate_records(self.records)

    def test_06_invalid_rating(self):
        self.records[0]["correctness"] = 6

        with self.assertRaises(ValueError):
            self.exporter.validate_records(self.records)

    def test_07_invalid_timestamp(self):
        self.records[0]["created_at"] = "invalid"

        with self.assertRaises(ValueError):
            self.exporter.validate_records(self.records)

    def test_08_missing_timestamp_timezone(self):
        self.records[0]["created_at"] = (
            "2026-12-23T12:00:00"
        )

        with self.assertRaises(ValueError):
            self.exporter.validate_records(self.records)

    def test_09_inconsistent_caption_change(self):
        self.records[0]["caption_changed"] = False

        with self.assertRaises(ValueError):
            self.exporter.validate_records(self.records)

    def test_10_invalid_metadata(self):

        for value in (0, -1, True, "640"):

            with self.subTest(value=value):

                records = deepcopy(self.records)

                records[0]["image_metadata"]["width"] = value

                with self.assertRaises(ValueError):
                    self.exporter.validate_records(records)

    # DATA INTEGRITY AND PRIVACY: 5 TESTS

    def test_11_original_records_unchanged(self):

        original = deepcopy(self.records)

        self.exporter.export_json(
            self.records, self.root / "test.json"
        )

        self.exporter.export_csv(
            self.records, self.root / "test.csv"
        )

        self.exporter.export_summary(
            self.records, self.root / "test.txt"
        )

        self.assertEqual(self.records, original)

    def test_12_metadata_allowlist(self):

        self.records[0]["image_metadata"]["private_path"] = (
            r"C:\Private\sample.jpg"
        )

        prepared = self.exporter.prepare_records(self.records)

        self.assertNotIn(
            "private_path",
            prepared[0]["image_metadata"],
        )

    def test_13_windows_source_path_removed(self):

        self.records[0]["image"] = (
            r"C:\Private\sample.jpg"
        )

        self.records[0]["image_metadata"]["filename"] = (
            r"C:\Private\sample.jpg"
        )

        prepared = self.exporter.prepare_records(self.records)

        self.assertEqual(
            prepared[0]["image"], "sample.jpg"
        )

        self.assertEqual(
            prepared[0]["image_metadata"]["filename"],
            "sample.jpg",
        )

    def test_14_posix_source_path_removed(self):

        self.records[0]["image"] = (
            "/home/private/sample.jpg"
        )

        prepared = self.exporter.prepare_records(self.records)

        self.assertEqual(
            prepared[0]["image"], "sample.jpg"
        )

    def test_15_unknown_record_fields_excluded(self):

        self.records[0]["private_information"] = "secret"

        prepared = self.exporter.prepare_records(self.records)

        self.assertNotIn(
            "private_information", prepared[0]
        )

    # EXPORT FORMATS: 5 TESTS

    def test_16_json_structure(self):

        path = self.root / "test.json"

        self.exporter.export_json(self.records, path)

        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        self.assertEqual(data["export_schema_version"], 1)
        self.assertEqual(data["records"], self.records)

        self.assertEqual(
            data["statistics"]["total_evaluations"], 1
        )

        self.assertEqual(
            data["disclaimer"], self.exporter.DISCLAIMER
        )

    def test_17_csv_structure(self):

        path = self.root / "test.csv"

        self.exporter.export_csv(self.records, path)

        with path.open(
            encoding="utf-8-sig",
            newline="",
        ) as file:

            reader = csv.DictReader(file)
            rows = list(reader)

            self.assertEqual(
                reader.fieldnames,
                list(self.exporter.CSV_FIELDS),
            )

        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]), 15)
        self.assertEqual(rows[0]["correctness"], "4")

        self.assertEqual(
            rows[0]["original_caption"],
            self.records[0]["original_caption"],
        )

    def test_18_csv_utf8_bom(self):

        path = self.root / "test.csv"

        self.exporter.export_csv(self.records, path)

        self.assertTrue(
            path.read_bytes().startswith(b"\xef\xbb\xbf")
        )

    def test_19_unicode_preservation(self):

        value = "Gr\u00fc\u00dfe \u2013 \u09ac\u09be\u0982\u09b2\u09be"

        self.records[0]["reviewer_comments"] = value

        json_path = self.root / "unicode.json"
        csv_path = self.root / "unicode.csv"

        self.exporter.export_json(self.records, json_path)
        self.exporter.export_csv(self.records, csv_path)

        payload = json.loads(
            json_path.read_text(encoding="utf-8")
        )

        self.assertEqual(
            payload["records"][0]["reviewer_comments"],
            value,
        )

        with csv_path.open(
            encoding="utf-8-sig",
            newline="",
        ) as file:

            row = next(csv.DictReader(file))

        self.assertEqual(row["reviewer_comments"], value)

    def test_20_summary_content(self):

        path = self.root / "summary.txt"

        self.exporter.export_summary(self.records, path)

        content = path.read_text(encoding="utf-8")

        self.assertIn("Saved evaluations: 1", content)

        self.assertIn(
            self.exporter.DISCLAIMER, content
        )

        self.assertIn(
            "END OF RESEARCH SUMMARY", content
        )

    # CSV FORMULA PROTECTION: 3 TESTS

    def test_21_formula_prefixes(self):

        for value in (
            "=1+1",
            "+1+1",
            "-1+1",
            "@SUM(1,2)",
            "  =1+1",
            "\t=1+1",
            "\r=1+1",
            "\n=1+1",
            "\uff1d1+1",
            "\uff0b1+1",
            "\uff0d1+1",
            "\uff201+1",
        ):

            with self.subTest(value=value):

                self.assertEqual(
                    self.exporter._sanitize_csv_cell(value),
                    "'" + value,
                )

    def test_22_normal_values_preserved(self):

        for value in (
            "Normal text",
            "A + B",
            "",
            4,
            0.4,
            True,
        ):

            with self.subTest(value=value):

                self.assertEqual(
                    self.exporter._sanitize_csv_cell(value),
                    value,
                )

    def test_23_formula_protection_in_actual_csv(self):

        self.records[0]["reviewer_comments"] = "=1+1"

        path = self.root / "formula.csv"

        self.exporter.export_csv(self.records, path)

        with path.open(
            encoding="utf-8-sig",
            newline="",
        ) as file:

            row = next(csv.DictReader(file))

        self.assertEqual(
            row["reviewer_comments"], "'=1+1"
        )

    # FILESYSTEM SAFETY: 7 TESTS

    def test_24_json_overwrite_rejected(self):

        path = self.root / "existing.json"
        path.write_bytes(b"original")

        with self.assertRaises(FileExistsError):
            self.exporter.export_json(self.records, path)

        self.assertEqual(path.read_bytes(), b"original")

    def test_25_csv_overwrite_rejected(self):

        path = self.root / "existing.csv"
        path.write_bytes(b"original")

        with self.assertRaises(FileExistsError):
            self.exporter.export_csv(self.records, path)

        self.assertEqual(path.read_bytes(), b"original")

    def test_26_txt_overwrite_rejected(self):

        path = self.root / "existing.txt"
        path.write_bytes(b"original")

        with self.assertRaises(FileExistsError):
            self.exporter.export_summary(self.records, path)

        self.assertEqual(path.read_bytes(), b"original")

    def test_27_invalid_extension(self):

        path = self.root / "wrong.txt"

        with self.assertRaises(ValueError):
            self.exporter.export_json(self.records, path)

        self.assertFalse(path.exists())

    def test_28_missing_destination_directory(self):

        path = self.root / "missing" / "test.json"

        with self.assertRaises(FileNotFoundError):
            self.exporter.export_json(self.records, path)

        self.assertFalse(path.exists())

    def test_29_publication_failure_cleanup(self):

        path = self.root / "failed.json"

        with patch(
            "app.core.research_exporter.os.link",
            side_effect=OSError("Simulated publication failure"),
        ):

            with self.assertRaises(OSError):
                self.exporter.export_json(self.records, path)

        self.assertFalse(path.exists())

        self.assertEqual(list(self.root.iterdir()), [])

    def test_30_successful_export_cleanup(self):

        path = self.root / "complete.json"

        self.exporter.export_json(self.records, path)

        self.assertEqual(
            list(self.root.iterdir()), [path]
        )



    # FINAL EXPORT HARDENING: 8 TESTS

    def test_31_csv_research_disclaimer(self):

        path = self.root / "disclaimer.csv"

        self.exporter.export_csv(self.records, path)

        with path.open(
            encoding="utf-8-sig",
            newline="",
        ) as file:

            row = next(csv.DictReader(file))

        self.assertEqual(
            row["research_disclaimer"],
            self.exporter.DISCLAIMER,
        )

    def test_32_invalid_validation_status(self):

        for value in ("valid", "failed", "pending"):

            with self.subTest(value=value):

                records = deepcopy(self.records)

                records[0]["image_metadata"][
                    "validation_status"
                ] = value

                with self.assertRaises(ValueError):
                    self.exporter.validate_records(records)

    def test_33_inconsistent_filenames(self):

        self.records[0]["image_metadata"]["filename"] = (
            "different.jpg"
        )

        with self.assertRaises(ValueError):
            self.exporter.validate_records(self.records)

    def test_34_unsupported_image_format(self):

        for value in (
            "GIF", "EXE", r"C:\Private\file"
        ):

            with self.subTest(value=value):

                records = deepcopy(self.records)

                records[0]["image_metadata"]["format"] = value

                with self.assertRaises(ValueError):
                    self.exporter.validate_records(records)

    def test_35_unsupported_color_mode(self):

        self.records[0]["image_metadata"]["mode"] = (
            r"C:\Private\file"
        )

        with self.assertRaises(ValueError):
            self.exporter.validate_records(self.records)

    def test_36_invalid_normalized_filename(self):

        for value in (
            "   ",
            "sample.jpg:private",
            "sample\x00.jpg",
        ):

            with self.subTest(value=value):

                records = deepcopy(self.records)

                records[0]["image"] = value

                records[0]["image_metadata"]["filename"] = (
                    value
                )

                with self.assertRaises(ValueError):
                    self.exporter.validate_records(records)

    def test_37_extended_formula_prefixes(self):

        for value in (
            "\ufeff=1+1",
            "\u200b=1+1",
            "\x01=1+1",
            " \ufeff +1+1",
        ):

            with self.subTest(value=value):

                self.assertEqual(
                    self.exporter._sanitize_csv_cell(value),
                    "'" + value,
                )

    def test_38_invalid_metadata_prevents_publication(self):

        self.records[0]["image_metadata"][
            "validation_status"
        ] = "failed"

        for method, extension in (
            (self.exporter.export_json, "json"),
            (self.exporter.export_csv, "csv"),
            (self.exporter.export_summary, "txt"),
        ):

            with self.subTest(extension=extension):

                path = self.root / f"invalid.{extension}"

                with self.assertRaises(ValueError):
                    method(self.records, path)

                self.assertFalse(path.exists())

        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
