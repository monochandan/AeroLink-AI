
import json
import sys
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from app.core.caption_review_store import CaptionReviewStore


class TestCaptionReviewStore(unittest.TestCase):

    def setUp(self):

        self.temp_directory = TemporaryDirectory()

        self.addCleanup(
            self.temp_directory.cleanup
        )

        self.directory = Path(
            self.temp_directory.name
        )

        self.store = CaptionReviewStore(
            self.directory
        )

        self.result = {
            "image": "example.jpg",
            "caption": "a cat sitting on a chair",
            "device": "cuda",
            "inference_seconds": 0.4114,
            "review_status": "unverified",
            "image_metadata": {
                "filename": "example.jpg",
                "format": "JPEG",
                "width": 640,
                "height": 480,
                "validation_status": "passed",
            },
        }

    def save_review(self, **overrides):

        arguments = {
            "result": self.result,
            "corrected_caption": (
                "A cat sitting on a wooden chair."
            ),
            "correctness": 5,
            "completeness": 4,
            "reviewer_comments": "Added detail.",
            "model_id": (
                "Salesforce/blip-image-captioning-base"
            ),
        }

        arguments.update(overrides)

        return self.store.add(**arguments)

    def test_empty_storage(self):

        self.assertEqual(self.store.load(), [])

    def test_save_valid_review(self):

        record = self.save_review()

        self.assertTrue(
            self.store.file_path.exists()
        )

        self.assertEqual(
            record["review_status"],
            "human_reviewed",
        )

        self.assertEqual(
            record["schema_version"], 1
        )

    def test_original_caption_preserved(self):

        record = self.save_review()

        self.assertEqual(
            record["original_caption"],
            self.result["caption"],
        )

        self.assertEqual(
            self.result["review_status"],
            "unverified",
        )

    def test_corrected_caption_preserved(self):

        record = self.save_review()

        self.assertEqual(
            record["corrected_caption"],
            "A cat sitting on a wooden chair.",
        )

        self.assertTrue(
            record["caption_changed"]
        )

    def test_unchanged_caption(self):

        record = self.save_review(
            corrected_caption=self.result["caption"]
        )

        self.assertFalse(
            record["caption_changed"]
        )

    def test_multiple_reviews_preserved(self):

        self.save_review()
        self.save_review()

        self.assertEqual(
            len(self.store.load()), 2
        )

    def test_unique_review_identifiers(self):

        first = self.save_review()
        second = self.save_review()

        self.assertNotEqual(
            first["id"], second["id"]
        )

    def test_persistence_after_reopening(self):

        original = self.save_review()

        reopened = CaptionReviewStore(
            self.directory
        )

        self.assertEqual(
            reopened.load(), [original]
        )

    def test_invalid_correctness_rating(self):

        for value in (0, 6, 2.5, True, "5"):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.save_review(
                        correctness=value
                    )

    def test_invalid_completeness_rating(self):

        with self.assertRaises(ValueError):

            self.save_review(
                completeness=6
            )

    def test_empty_corrected_caption(self):

        with self.assertRaises(ValueError):

            self.save_review(
                corrected_caption="   "
            )

    def test_missing_result_field(self):

        del self.result["caption"]

        with self.assertRaises(ValueError):

            self.save_review()

    def test_invalid_inference_duration(self):

        for value in (-1, float("nan"), float("inf")):

            with self.subTest(value=value):

                self.result["inference_seconds"] = value

                with self.assertRaises(ValueError):

                    self.save_review()

    def test_failed_image_validation(self):

        self.result["image_metadata"][
            "validation_status"
        ] = "failed"

        with self.assertRaises(ValueError):

            self.save_review()

    def test_metadata_filename_mismatch(self):

        self.result["image_metadata"][
            "filename"
        ] = "different.jpg"

        with self.assertRaises(ValueError):

            self.save_review()

    def test_unicode_comments(self):

        comments = "Gute Beschreibung."

        record = self.save_review(
            reviewer_comments=comments + " Größe"
        )

        self.assertEqual(
            self.store.load()[0]["reviewer_comments"],
            record["reviewer_comments"],
        )

    def test_corrupted_storage_preserved(self):

        invalid_content = "{invalid json"

        self.store.file_path.write_text(
            invalid_content,
            encoding="utf-8",
        )

        with self.assertRaises(json.JSONDecodeError):

            self.save_review()

        self.assertEqual(
            self.store.file_path.read_text(
                encoding="utf-8"
            ),
            invalid_content,
        )

    def test_invalid_storage_structure(self):

        self.store.file_path.write_text(
            "{}",
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):

            self.store.load()

    def test_no_temporary_files_remaining(self):

        self.save_review()

        self.assertEqual(
            list(self.directory.glob("*.tmp")),
            [],
        )

    def test_failed_write_preserves_history(self):

        self.save_review()

        previous = self.store.file_path.read_bytes()

        with patch(
            "app.core.caption_review_store.json.dump",
            side_effect=OSError("Simulated write failure"),
        ):

            with self.assertRaises(OSError):

                self.save_review()

        self.assertEqual(
            self.store.file_path.read_bytes(),
            previous,
        )

        self.assertEqual(
            list(self.directory.glob("*.tmp")),
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
