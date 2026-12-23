def main():
    from pathlib import Path
    from time import perf_counter

    import torch
    from PIL import Image
    from transformers import BlipProcessor, BlipForConditionalGeneration

    MODEL_ID = "Salesforce/blip-image-captioning-base"

    # Replace with the filename of an ordinary photograph.
    IMAGE_PATH = Path(__file__).resolve().parents[1] / "assets/research_images/img_09.jpg"

    device = "cuda" if torch.cuda.is_available() else "cpu"

    print("Device:", device)
    print("Loading model...")

    start = perf_counter()

    processor = BlipProcessor.from_pretrained(MODEL_ID)

    model = BlipForConditionalGeneration.from_pretrained(
        MODEL_ID
    ).to(device)

    model.eval()

    print(f"Model loading time: {perf_counter() - start:.2f} seconds")

    with Image.open(IMAGE_PATH) as source:
        image = source.convert("RGB")

    inputs = processor(
        images=image,
        return_tensors="pt"
    ).to(device)

    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=30)

    caption = processor.decode(
        output[0],
        skip_special_tokens=True
    )

    print("Image:", IMAGE_PATH.name)
    print("Generated caption:", caption)


if __name__ == "__main__":
    main()
