
import json
import math
import sys
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

from app.vision.image_quality import ImageQualityAnalyzer


class TestImageQualityAnalyzer(unittest.TestCase):

    def setUp(self):

        self.temporary = TemporaryDirectory()

        self.directory = Path(self.temporary.name)

        self.addCleanup(self.temporary.cleanup)

    def save_image(self, name, array):

        path = self.directory / name

        Image.fromarray(
            np.asarray(array, dtype=np.uint8)
        ).save(path)

        return path

    def assess_array(self, name, array):

        path = self.save_image(name, array)

        return ImageQualityAnalyzer.assess(path)

    def uniform_image(
        self,
        value,
        width=256,
        height=256,
    ):

        return np.full(
            (height, width),
            value,
            dtype=np.uint8,
        )

    def checkerboard(self):

        y, x = np.indices((256, 256))

        return (
            ((x // 16 + y // 16) % 2) * 255
        ).astype(np.uint8)

    def contrast_image(self, low, high):

        image = np.full(
            (256, 256),
            low,
            dtype=np.uint8,
        )

        image[:, 128:] = high

        return image

    def test_uniform_image_metrics(self):

        result = self.assess_array(
            "uniform.png",
            self.uniform_image(128),
        )

        metrics = result["metrics"]

        self.assertEqual(metrics["brightness"], 128.0)
        self.assertEqual(metrics["contrast"], 0.0)
        self.assertEqual(metrics["sharpness"], 0.0)

    def test_dark_image(self):

        result = self.assess_array(
            "dark.png",
            self.uniform_image(20),
        )

        self.assertEqual(
            result["classifications"]["brightness"],
            "dark",
        )

    def test_intermediate_brightness(self):

        result = self.assess_array(
            "intermediate.png",
            self.uniform_image(128),
        )

        self.assertEqual(
            result["classifications"]["brightness"],
            "intermediate",
        )

    def test_bright_image(self):

        result = self.assess_array(
            "bright.png",
            self.uniform_image(245),
        )

        self.assertEqual(
            result["classifications"]["brightness"],
            "bright",
        )

    def test_dark_pixel_percentage(self):

        result = self.assess_array(
            "black.png",
            self.uniform_image(0),
        )

        self.assertEqual(
            result["metrics"]["dark_pixel_percent"],
            100.0,
        )

        self.assertEqual(
            result["metrics"]["bright_pixel_percent"],
            0.0,
        )

    def test_bright_pixel_percentage(self):

        result = self.assess_array(
            "white.png",
            self.uniform_image(255),
        )

        self.assertEqual(
            result["metrics"]["bright_pixel_percent"],
            100.0,
        )

        self.assertEqual(
            result["metrics"]["dark_pixel_percent"],
            0.0,
        )

    def test_mixed_pixel_distribution(self):

        image = self.contrast_image(0, 255)

        result = self.assess_array(
            "mixed.png",
            image,
        )

        self.assertEqual(
            result["metrics"]["dark_pixel_percent"],
            50.0,
        )

        self.assertEqual(
            result["metrics"]["bright_pixel_percent"],
            50.0,
        )

    def test_low_contrast(self):

        result = self.assess_array(
            "low_contrast.png",
            self.contrast_image(118, 138),
        )

        self.assertEqual(
            result["metrics"]["contrast"],
            10.0,
        )

        self.assertEqual(
            result["classifications"]["contrast"],
            "low",
        )

    def test_moderate_contrast(self):

        result = self.assess_array(
            "moderate_contrast.png",
            self.contrast_image(88, 168),
        )

        self.assertEqual(
            result["metrics"]["contrast"],
            40.0,
        )

        self.assertEqual(
            result["classifications"]["contrast"],
            "moderate",
        )

    def test_high_contrast(self):

        result = self.assess_array(
            "high_contrast.png",
            self.contrast_image(28, 228),
        )

        self.assertEqual(
            result["metrics"]["contrast"],
            100.0,
        )

        self.assertEqual(
            result["classifications"]["contrast"],
            "high",
        )

    def test_sharp_checkerboard(self):

        result = self.assess_array(
            "checkerboard.png",
            self.checkerboard(),
        )

        self.assertEqual(
            result["classifications"]["edge_detail"],
            "high",
        )

    def test_blur_reduces_edge_detail(self):

        original = self.checkerboard()

        moderate = cv2.GaussianBlur(
            original,
            (9, 9),
            2.0,
        )

        strong = cv2.GaussianBlur(
            original,
            (31, 31),
            8.0,
        )

        scores = []

        for name, image in (
            ("original.png", original),
            ("moderate.png", moderate),
            ("strong.png", strong),
        ):

            result = self.assess_array(name, image)

            scores.append(
                result["metrics"]["sharpness"]
            )

        self.assertGreater(scores[0], scores[1])

        self.assertGreater(scores[1], scores[2])

        print(
            "\nControlled blur scores:",
            scores,
        )

    def test_low_edge_detail_advisory(self):

        result = self.assess_array(
            "smooth.png",
            self.uniform_image(128),
        )

        self.assertEqual(
            result["classifications"]["edge_detail"],
            "low",
        )

        self.assertTrue(
            any(
                "Low edge detail" in advisory
                for advisory in result["advisories"]
            )
        )

    def test_limited_resolution(self):

        result = self.assess_array(
            "small.png",
            self.uniform_image(
                128,
                width=128,
                height=128,
            ),
        )

        self.assertEqual(
            result["classifications"]["resolution"],
            "limited",
        )

    def test_standard_resolution(self):

        result = self.assess_array(
            "large.png",
            self.uniform_image(
                128,
                width=640,
                height=640,
            ),
        )

        self.assertEqual(
            result["classifications"]["resolution"],
            "standard",
        )

    def test_analysis_dimension_limit(self):

        result = self.assess_array(
            "wide.png",
            self.uniform_image(
                128,
                width=1200,
                height=600,
            ),
        )

        self.assertEqual(
            result["analysis_dimensions"],
            {
                "width": 512,
                "height": 256,
            },
        )

    def test_small_image_not_upscaled(self):

        result = self.assess_array(
            "not_upscaled.png",
            self.uniform_image(
                128,
                width=128,
                height=256,
            ),
        )

        self.assertEqual(
            result["analysis_dimensions"],
            {
                "width": 128,
                "height": 256,
            },
        )

    def test_exif_orientation(self):

        path = self.directory / "oriented.jpg"

        image = Image.new(
            "RGB",
            (128, 256),
            color=(128, 128, 128),
        )

        exif = image.getexif()

        exif[274] = 6

        image.save(path, exif=exif)

        result = ImageQualityAnalyzer.assess(path)

        self.assertEqual(
            result["dimensions"]["width"],
            256,
        )

        self.assertEqual(
            result["dimensions"]["height"],
            128,
        )

    def test_missing_image_rejected(self):

        with self.assertRaises(FileNotFoundError):

            ImageQualityAnalyzer.assess(
                self.directory / "missing.png"
            )

    def test_invalid_image_rejected(self):

        path = self.directory / "invalid.png"

        path.write_text(
            "Not an image",
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):

            ImageQualityAnalyzer.assess(path)

    def test_classification_boundaries(self):

        classify = ImageQualityAnalyzer.classify_range

        self.assertEqual(
            classify(49.9, 50, 150),
            "low",
        )

        self.assertEqual(
            classify(50, 50, 150),
            "moderate",
        )

        self.assertEqual(
            classify(150, 50, 150),
            "moderate",
        )

        self.assertEqual(
            classify(150.1, 50, 150),
            "high",
        )

    def test_json_serialization(self):

        result = self.assess_array(
            "json.png",
            self.checkerboard(),
        )

        encoded = json.dumps(
            result,
            allow_nan=False,
        )

        self.assertEqual(
            json.loads(encoded),
            result,
        )

    def test_finite_metric_values(self):

        result = self.assess_array(
            "finite.png",
            self.checkerboard(),
        )

        for value in result["metrics"].values():

            self.assertTrue(
                math.isfinite(value)
            )

    def test_result_metadata(self):

        result = self.assess_array(
            "metadata.png",
            self.uniform_image(128),
        )

        self.assertEqual(result["schema_version"], 1)

        self.assertEqual(result["method_version"], "1.0")

        self.assertEqual(result["device"], "cpu")

        self.assertEqual(
            result["assessment_status"],
            "experimental",
        )

        self.assertEqual(
            result["validation_status"],
            "passed",
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
