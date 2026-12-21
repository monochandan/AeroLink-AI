
from pathlib import Path

import cv2
import numpy as np

from PIL import Image, ImageOps

from app.vision.image_validator import ImageValidator


class ImageQualityAnalyzer:
    """Experimental quality measurements for ordinary photographs."""

    SCHEMA_VERSION = 1

    METHOD_VERSION = "1.0"

    MAX_ANALYSIS_DIMENSION = 512

    SHARPNESS_LOW = 50.0
    SHARPNESS_HIGH = 150.0

    BRIGHTNESS_LOW = 50.0
    BRIGHTNESS_HIGH = 205.0

    CONTRAST_LOW = 25.0
    CONTRAST_HIGH = 50.0

    DARK_PIXEL_THRESHOLD = 15
    BRIGHT_PIXEL_THRESHOLD = 240

    PIXEL_WARNING_PERCENT = 20.0

    MIN_RECOMMENDED_MEGAPIXELS = 0.3

    @staticmethod
    def classify_range(value, low, high):

        if value < low:
            return "low"

        if value > high:
            return "high"

        return "moderate"

    @classmethod
    def assess(cls, image_path):

        image_path = Path(image_path)

        metadata = ImageValidator.validate(image_path)

        with Image.open(image_path) as source:

            image = ImageOps.exif_transpose(
                source
            ).convert("RGB")

        rgb = np.asarray(image)

        gray = cv2.cvtColor(
            rgb,
            cv2.COLOR_RGB2GRAY,
        )

        height, width = gray.shape

        megapixels = width * height / 1_000_000

        scale = min(
            1.0,
            cls.MAX_ANALYSIS_DIMENSION
            / max(width, height),
        )

        if scale < 1.0:

            analysis_width = max(
                1,
                round(width * scale),
            )

            analysis_height = max(
                1,
                round(height * scale),
            )

            analysis_gray = cv2.resize(
                gray,
                (analysis_width, analysis_height),
                interpolation=cv2.INTER_AREA,
            )

        else:

            analysis_gray = gray

        sharpness = float(
            cv2.Laplacian(
                analysis_gray,
                cv2.CV_64F,
            ).var()
        )

        brightness = float(gray.mean())

        contrast = float(gray.std())

        dark_percent = float(
            np.mean(
                gray <= cls.DARK_PIXEL_THRESHOLD
            ) * 100
        )

        bright_percent = float(
            np.mean(
                gray >= cls.BRIGHT_PIXEL_THRESHOLD
            ) * 100
        )

        sharpness_class = cls.classify_range(
            sharpness,
            cls.SHARPNESS_LOW,
            cls.SHARPNESS_HIGH,
        )

        contrast_class = cls.classify_range(
            contrast,
            cls.CONTRAST_LOW,
            cls.CONTRAST_HIGH,
        )

        if brightness < cls.BRIGHTNESS_LOW:

            brightness_class = "dark"

        elif brightness > cls.BRIGHTNESS_HIGH:

            brightness_class = "bright"

        else:

            brightness_class = "intermediate"

        resolution_class = (
            "limited"
            if megapixels < cls.MIN_RECOMMENDED_MEGAPIXELS
            else "standard"
        )

        advisories = []

        if sharpness_class == "low":

            advisories.append(
                "Low edge detail detected. "
                "This may reflect blur or smooth image content."
            )

        if brightness_class == "dark":

            advisories.append(
                "Low mean brightness detected."
            )

        if brightness_class == "bright":

            advisories.append(
                "High mean brightness detected."
            )

        if contrast_class == "low":

            advisories.append(
                "Low grayscale contrast detected."
            )

        if dark_percent > cls.PIXEL_WARNING_PERCENT:

            advisories.append(
                "Large proportion of dark pixels detected."
            )

        if bright_percent > cls.PIXEL_WARNING_PERCENT:

            advisories.append(
                "Large proportion of bright pixels detected."
            )

        if resolution_class == "limited":

            advisories.append(
                "Image resolution is below the "
                "experimental 0.3 megapixel threshold."
            )

        return {
            "schema_version": cls.SCHEMA_VERSION,
            "method_version": cls.METHOD_VERSION,
            "image": image_path.name,
            "validation_status": metadata["validation_status"],
            "assessment_status": "experimental",
            "device": "cpu",
            "dimensions": {
                "width": width,
                "height": height,
                "megapixels": round(megapixels, 3),
                "aspect_ratio": round(width / height, 4),
            },
            "analysis_dimensions": {
                "width": analysis_gray.shape[1],
                "height": analysis_gray.shape[0],
            },
            "metrics": {
                "sharpness": round(sharpness, 3),
                "brightness": round(brightness, 3),
                "contrast": round(contrast, 3),
                "dark_pixel_percent": round(
                    dark_percent, 3
                ),
                "bright_pixel_percent": round(
                    bright_percent, 3
                ),
            },
            "classifications": {
                "edge_detail": sharpness_class,
                "brightness": brightness_class,
                "contrast": contrast_class,
                "resolution": resolution_class,
            },
            "advisories": advisories,
        }
