
import os
from pathlib import Path
from time import perf_counter

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

import torch
from PIL import Image, ImageOps

from app.vision.image_validator import ImageValidator
from transformers import (
    BlipProcessor,
    BlipForConditionalGeneration,
)


class ImageCaptioner:

    MODEL_ID = "Salesforce/blip-image-captioning-base"

    def __init__(self):
        self.device = (
            "cuda" if torch.cuda.is_available()
            else "cpu"
        )

        self.processor = None
        self.model = None

    def load_model(self):

        if self.model is not None:
            return

        processor = BlipProcessor.from_pretrained(
            self.MODEL_ID,
            local_files_only=True,
        )

        model = BlipForConditionalGeneration.from_pretrained(
            self.MODEL_ID,
            local_files_only=True,
        ).to(self.device)

        model.eval()

        self.processor = processor
        self.model = model

    def generate_caption(self, image_path):

        image_path = Path(image_path)

        metadata = ImageValidator.validate(image_path)

        with Image.open(image_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")

        self.load_model()

        inputs = self.processor(
            images=image,
            return_tensors="pt",
        ).to(self.device)

        if self.device == "cuda":
            torch.cuda.synchronize()

        start = perf_counter()

        with torch.inference_mode():
            output = self.model.generate(
                **inputs,
                max_new_tokens=30,
                do_sample=False,
                num_beams=1,
            )

        if self.device == "cuda":
            torch.cuda.synchronize()

        elapsed = perf_counter() - start

        caption = self.processor.decode(
            output[0],
            skip_special_tokens=True,
        ).strip()

        return {
            "image": image_path.name,
            "caption": caption,
            "device": self.device,
            "inference_seconds": round(elapsed, 4),
            "review_status": "unverified",
            "image_metadata": metadata,
        }
