"""Automated tests for descriptive caption evaluation statistics."""

import json
import math
import unittest

from copy import deepcopy

from app.core.research_statistics import ResearchStatistics


def make_record(
    record_id="review-001",
    image="photo_01.jpg",
    model="example-model",
    correctness=4,
    completeness=5,
    duration=0.25,
    device="cuda",
    changed=True,
):
    """Create an independent synthetic evaluation record."""

    return {
        "schema_version": 1,
        "id": record_id,
        "image": image,
        "model": model,
        "correctness": correctness,
        "completeness": completeness,
        "inference_seconds": duration,
        "device": device,
        "caption_changed": changed,
        "review_status": "human_reviewed",
    }


class TestResearchStatistics(unittest.TestCase):

    def setUp(self):

        self.records = [
            make_record(),
            make_record(
                record_id="review-002",
                image="photo_02.jpg",
                correctness=2,
                completeness=3,
                duration=0.75,
                device="cpu",
                changed=False,
            ),
        ]

    # ==============================================
    # Statistical calculations: 10 tests
    # ==============================================

    def test_empty_dataset(self):

        result = ResearchStatistics.summarize([])

        self.assertEqual(
            result["total_evaluations"], 0
        )

        self.assertEqual(
            result["distinct_image_filenames"], 0
        )

        for field in (
            "correctness",
            "completeness",
            "inference_duration_ms",
        ):

            self.assertEqual(
                result[field]["count"], 0
            )

            for metric in (
                "mean",
                "median",
                "minimum",
                "maximum",
            ):

                self.assertIsNone(
                    result[field][metric]
                )

        self.assertIsNone(
            result["caption_changes"]["changed_percent"]
        )

        self.assertEqual(
            result["device_counts"],
            {"cpu": 0, "cuda": 0},
        )

        self.assertEqual(
            result["model_counts"], {}
        )

    def test_single_record(self):

        result = ResearchStatistics.summarize(
            [make_record()]
        )

        self.assertEqual(
            result["total_evaluations"], 1
        )

        self.assertEqual(
            result["correctness"]["mean"], 4
        )

        self.assertEqual(
            result["completeness"]["mean"], 5
        )

        self.assertEqual(
            result["inference_duration_ms"]["mean"],
            250.0,
        )

    def test_correctness_statistics(self):

        result = ResearchStatistics.summarize(
            self.records
        )

        self.assertEqual(
            result["correctness"],
            {
                "count": 2,
                "mean": 3.0,
                "median": 3.0,
                "minimum": 2,
                "maximum": 4,
            },
        )

    def test_completeness_statistics(self):

        result = ResearchStatistics.summarize(
            self.records
        )

        self.assertEqual(
            result["completeness"],
            {
                "count": 2,
                "mean": 4.0,
                "median": 4.0,
                "minimum": 3,
                "maximum": 5,
            },
        )

    def test_inference_duration_statistics(self):

        result = ResearchStatistics.summarize(
            self.records
        )

        self.assertEqual(
            result["inference_duration_ms"],
            {
                "count": 2,
                "mean": 500.0,
                "median": 500.0,
                "minimum": 250.0,
                "maximum": 750.0,
            },
        )

    def test_odd_number_median(self):

        records = [
            make_record(
                record_id="a",
                correctness=1,
            ),
            make_record(
                record_id="b",
                correctness=2,
            ),
            make_record(
                record_id="c",
                correctness=5,
            ),
        ]

        result = ResearchStatistics.summarize(
            records
        )

        self.assertEqual(
            result["correctness"]["median"], 2
        )

        self.assertEqual(
            result["correctness"]["mean"], 2.667
        )

    def test_rating_distributions(self):

        result = ResearchStatistics.summarize(
            self.records
        )

        self.assertEqual(
            result["correctness_distribution"],
            {
                "1": 0,
                "2": 1,
                "3": 0,
                "4": 1,
                "5": 0,
            },
        )

        self.assertEqual(
            result["completeness_distribution"],
            {
                "1": 0,
                "2": 0,
                "3": 1,
                "4": 0,
                "5": 1,
            },
        )

    def test_caption_change_statistics(self):

        result = ResearchStatistics.summarize(
            self.records
        )

        self.assertEqual(
            result["caption_changes"],
            {
                "changed": 1,
                "unchanged": 1,
                "changed_percent": 50.0,
            },
        )

    def test_model_and_device_counts(self):

        records = deepcopy(self.records)

        records[1]["model"] = "another-model"

        result = ResearchStatistics.summarize(
            records
        )

        self.assertEqual(
            result["model_counts"],
            {
                "another-model": 1,
                "example-model": 1,
            },
        )

        self.assertEqual(
            result["device_counts"],
            {"cpu": 1, "cuda": 1},
        )

    def test_distinct_image_filenames(self):

        records = deepcopy(self.records)

        records[1]["image"] = records[0]["image"]

        result = ResearchStatistics.summarize(
            records
        )

        self.assertEqual(
            result["total_evaluations"], 2
        )

        self.assertEqual(
            result["distinct_image_filenames"], 1
        )

    # ==============================================
    # Invalid data rejection: 16 tests
    # ==============================================

    def test_invalid_dataset_type(self):

        for value in (None, {}, "invalid", 123, ()):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        value
                    )

    def test_invalid_record_type(self):

        for value in (None, [], "invalid", 123):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [value]
                    )

    def test_missing_required_fields(self):

        for field in ResearchStatistics.REQUIRED_FIELDS:

            with self.subTest(field=field):

                record = make_record()

                del record[field]

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_unsupported_schema_version(self):

        for value in (0, 2, "1", True, None):

            with self.subTest(value=value):

                record = make_record()

                record["schema_version"] = value

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_duplicate_evaluation_id(self):

        records = [
            make_record(),
            make_record(),
        ]

        with self.assertRaises(ValueError):

            ResearchStatistics.summarize(records)

    def test_invalid_identifier(self):

        for value in ("", " ", None, 123):

            with self.subTest(value=value):

                record = make_record()

                record["id"] = value

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_invalid_image_filename(self):

        for value in ("", " ", None, 123):

            with self.subTest(value=value):

                record = make_record()

                record["image"] = value

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_invalid_model_identifier(self):

        for value in ("", " ", None, 123):

            with self.subTest(value=value):

                record = make_record()

                record["model"] = value

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_invalid_correctness_rating(self):

        for value in (0, 6, -1, 2.5, "4", True, None):

            with self.subTest(value=value):

                record = make_record()

                record["correctness"] = value

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_invalid_completeness_rating(self):

        for value in (0, 6, -1, 3.5, "5", False, None):

            with self.subTest(value=value):

                record = make_record()

                record["completeness"] = value

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_negative_inference_duration(self):

        record = make_record(duration=-0.1)

        with self.assertRaises(ValueError):

            ResearchStatistics.summarize(
                [record]
            )

    def test_invalid_duration_type(self):

        for value in ("0.5", True, None, []):

            with self.subTest(value=value):

                record = make_record(
                    duration=value
                )

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_nonfinite_inference_duration(self):

        for value in (
            math.nan,
            math.inf,
            -math.inf,
            1e308,
            10 ** 400,
        ):

            with self.subTest(value=value):

                record = make_record(
                    duration=value
                )

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_unsupported_device(self):

        for value in ("mps", "gpu", "", None):

            with self.subTest(value=value):

                record = make_record(
                    device=value
                )

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_invalid_caption_change_flag(self):

        for value in (1, 0, "true", None):

            with self.subTest(value=value):

                record = make_record(
                    changed=value
                )

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    def test_unreviewed_record(self):

        for value in (
            "unverified",
            "pending",
            "",
            None,
        ):

            with self.subTest(value=value):

                record = make_record()

                record["review_status"] = value

                with self.assertRaises(ValueError):

                    ResearchStatistics.summarize(
                        [record]
                    )

    # ==============================================
    # Data integrity and serialization: 4 tests
    # ==============================================

    def test_input_records_not_modified(self):

        original = deepcopy(self.records)

        ResearchStatistics.summarize(
            self.records
        )

        self.assertEqual(
            self.records, original
        )

    def test_deterministic_results(self):

        first = ResearchStatistics.summarize(
            self.records
        )

        second = ResearchStatistics.summarize(
            list(reversed(self.records))
        )

        self.assertEqual(first, second)

    def test_json_serialization(self):

        for records in ([], self.records):

            with self.subTest(records=records):

                result = ResearchStatistics.summarize(
                    records
                )

                encoded = json.dumps(
                    result,
                    allow_nan=False,
                )

                decoded = json.loads(encoded)

                self.assertEqual(
                    decoded, result
                )

    def test_zero_duration_and_rating_boundaries(self):

        record = make_record(
            correctness=1,
            completeness=5,
            duration=0.0,
        )

        result = ResearchStatistics.summarize(
            [record]
        )

        self.assertEqual(
            result["correctness"]["mean"], 1
        )

        self.assertEqual(
            result["completeness"]["mean"], 5
        )

        self.assertEqual(
            result["inference_duration_ms"]["mean"],
            0.0,
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
