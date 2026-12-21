
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from app.vision.image_validator import ImageValidator


class TestImageValidator(unittest.TestCase):

    def setUp(self):
        self.temp_directory = TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        self.directory = Path(self.temp_directory.name)

    def create_image(self, name, size=(128, 128)):
        path = self.directory / name

        with Image.new("RGB", size, "blue") as image:
            image.save(path)

        return path

    def test_valid_jpeg(self):
        path = self.create_image("valid.jpg")

        result = ImageValidator.validate(path)

        self.assertEqual(result["format"], "JPEG")
        self.assertEqual(result["validation_status"], "passed")

    def test_valid_png(self):
        path = self.create_image("valid.png")

        result = ImageValidator.validate(path)

        self.assertEqual(result["format"], "PNG")

    def test_valid_webp(self):
        path = self.create_image("valid.webp")

        result = ImageValidator.validate(path)

        self.assertEqual(result["format"], "WEBP")

    def test_missing_file(self):
        path = self.directory / "missing.jpg"

        with self.assertRaises(FileNotFoundError):
            ImageValidator.validate(path)

    def test_empty_file(self):
        path = self.directory / "empty.jpg"
        path.touch()

        with self.assertRaisesRegex(ValueError, "empty"):
            ImageValidator.validate(path)

    def test_invalid_image_content(self):
        path = self.directory / "invalid.jpg"
        path.write_text(
            "This is not an image.",
            encoding="utf-8",
        )

        with self.assertRaisesRegex(
            ValueError, "Invalid or unreadable"
        ):
            ImageValidator.validate(path)

    def test_unsupported_format(self):
        path = self.create_image("unsupported.bmp")

        with self.assertRaisesRegex(
            ValueError, "Unsupported image format"
        ):
            ImageValidator.validate(path)

    def test_small_width(self):
        path = self.create_image(
            "small_width.png",
            size=(63, 128),
        )

        with self.assertRaisesRegex(
            ValueError, "dimensions are too small"
        ):
            ImageValidator.validate(path)

    def test_small_height(self):
        path = self.create_image(
            "small_height.png",
            size=(128, 63),
        )

        with self.assertRaisesRegex(
            ValueError, "dimensions are too small"
        ):
            ImageValidator.validate(path)

    def test_minimum_dimensions(self):
        path = self.create_image(
            "minimum.png",
            size=(64, 64),
        )

        result = ImageValidator.validate(path)

        self.assertEqual(result["width"], 64)
        self.assertEqual(result["height"], 64)

    def test_excessive_pixel_count(self):
        path = self.create_image(
            "large.png",
            size=(5001, 5000),
        )

        with self.assertRaisesRegex(
            ValueError, "pixel limit"
        ):
            ImageValidator.validate(path)

    def test_excessive_file_size(self):
        path = self.directory / "oversized.jpg"

        with path.open("wb") as file:
            file.truncate(
                ImageValidator.MAX_FILE_SIZE + 1
            )

        with self.assertRaisesRegex(
            ValueError, "file limit"
        ):
            ImageValidator.validate(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
