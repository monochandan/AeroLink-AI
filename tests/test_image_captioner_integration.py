
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image, ImageOps


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from app.vision.image_captioner import ImageCaptioner


class TestImageCaptionerIntegration(unittest.TestCase):

    def setUp(self):
        self.temp_directory = TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        self.directory = Path(self.temp_directory.name)
        self.captioner = ImageCaptioner()

    def test_missing_image_rejected_before_model_loading(self):
        path = self.directory / "missing.jpg"

        with patch.object(
            self.captioner, "load_model"
        ) as load_model:

            with self.assertRaises(FileNotFoundError):
                self.captioner.generate_caption(path)

            load_model.assert_not_called()

    def test_invalid_image_rejected_before_model_loading(self):
        path = self.directory / "invalid.jpg"
        path.write_text("Invalid photograph", encoding="utf-8")

        with patch.object(
            self.captioner, "load_model"
        ) as load_model:

            with self.assertRaises(ValueError):
                self.captioner.generate_caption(path)

            load_model.assert_not_called()

    def test_small_image_rejected_before_model_loading(self):
        path = self.directory / "small.png"

        with Image.new("RGB", (32, 32), "blue") as image:
            image.save(path)

        with patch.object(
            self.captioner, "load_model"
        ) as load_model:

            with self.assertRaises(ValueError):
                self.captioner.generate_caption(path)

            load_model.assert_not_called()

    def test_exif_orientation_normalization(self):
        path = self.directory / "orientation.jpg"

        with Image.new("RGB", (128, 256), "blue") as image:
            exif = image.getexif()
            exif[274] = 6

            image.save(path, exif=exif)

        with Image.open(path) as source:
            normalized = ImageOps.exif_transpose(source)

            self.assertEqual(normalized.size, (256, 128))

    def test_initial_model_state(self):
        self.assertIsNone(self.captioner.model)
        self.assertIsNone(self.captioner.processor)


if __name__ == "__main__":
    unittest.main(verbosity=2)
