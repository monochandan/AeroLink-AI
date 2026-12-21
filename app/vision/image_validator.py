
from pathlib import Path

from PIL import Image, UnidentifiedImageError


class ImageValidator:
    """Validate local photographs before AI processing."""

    SUPPORTED_FORMATS = {
        "JPEG",
        "PNG",
        "WEBP",
    }

    MAX_FILE_SIZE = 20 * 1024 * 1024
    MAX_PIXELS = 25_000_000
    MIN_WIDTH = 64
    MIN_HEIGHT = 64

    @classmethod
    def validate(cls, image_path):
        image_path = Path(image_path)

        if not image_path.is_file():
            raise FileNotFoundError(image_path)

        file_size = image_path.stat().st_size

        if file_size == 0:
            raise ValueError("The image file is empty.")

        if file_size > cls.MAX_FILE_SIZE:
            raise ValueError("Image exceeds the 20 MiB file limit.")

        try:
            with Image.open(image_path) as image:
                image_format = image.format
                width, height = image.size
                mode = image.mode

                if image_format not in cls.SUPPORTED_FORMATS:
                    raise ValueError(
                        f"Unsupported image format: {image_format}"
                    )

                if width < cls.MIN_WIDTH or height < cls.MIN_HEIGHT:
                    raise ValueError("Image dimensions are too small.")

                if width * height > cls.MAX_PIXELS:
                    raise ValueError("Image exceeds the pixel limit.")

                image.verify()

            # Reopen and decode to check that pixel data is readable.
            with Image.open(image_path) as image:
                image.load()

        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            OSError,
        ) as error:
            raise ValueError(
                f"Invalid or unreadable image: {image_path.name}"
            ) from error

        return {
            "filename": image_path.name,
            "format": image_format,
            "width": width,
            "height": height,
            "mode": mode,
            "file_size_bytes": file_size,
            "megapixels": round(width * height / 1_000_000, 3),
            "validation_status": "passed",
        }
