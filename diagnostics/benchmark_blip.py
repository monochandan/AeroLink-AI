
import os
import json
from pathlib import Path
from datetime import datetime
from time import perf_counter
from statistics import mean, median





BASE_DIR = Path(__file__).resolve().parents[1]
IMAGE_DIR = BASE_DIR / "assets" / "research_images"
RESULT_DIR = BASE_DIR / "assets" / "research_results"

MODEL_ID = "Salesforce/blip-image-captioning-base"

IMAGE_NAMES = [
    "img_01.webp",
    "img_02.jpg",
    "img_03.jpg",
    "img_04.webp",
    "img_05.jpg",
]

WARMUP_ITERATIONS = 2
REPETITIONS = 3
MAX_NEW_TOKENS = 30


def mib(value):
    return round(value / 1024**2, 2)


def main():

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

    import torch
    import transformers

    from PIL import Image

    from transformers import (
        BlipProcessor,
        BlipForConditionalGeneration,
    )

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable.")

    device = torch.device("cuda:0")

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    for name in IMAGE_NAMES:
        if not (IMAGE_DIR / name).is_file():
            raise FileNotFoundError(IMAGE_DIR / name)

    print("===== BLIP IMAGE CAPTION BENCHMARK =====")
    print("GPU:", torch.cuda.get_device_name(device))
    print("PyTorch:", torch.__version__)
    print("Transformers:", transformers.__version__)

    torch.cuda.synchronize()
    start = perf_counter()

    processor = BlipProcessor.from_pretrained(
        MODEL_ID,
        local_files_only=True,
    )

    model = BlipForConditionalGeneration.from_pretrained(
        MODEL_ID,
        local_files_only=True,
    ).to(device)

    model.eval()

    torch.cuda.synchronize()
    loading_time = perf_counter() - start

    print(f"Model loading: {loading_time:.3f} seconds")

    prepared_images = {}

    for name in IMAGE_NAMES:
        with Image.open(IMAGE_DIR / name) as source:
            image = source.convert("RGB")

        prepared_images[name] = processor(
            images=image,
            return_tensors="pt",
        ).to(device)

    print("\n===== GPU WARM-UP =====")

    with torch.inference_mode():
        for i in range(WARMUP_ITERATIONS):
            model.generate(
                **prepared_images[IMAGE_NAMES[0]],
                max_new_tokens=MAX_NEW_TOKENS,
                do_sample=False,
                num_beams=1,
            )

            torch.cuda.synchronize()
            print(f"Warm-up {i + 1}: completed")

    torch.cuda.reset_peak_memory_stats(device)

    baseline_memory = mib(
        torch.cuda.memory_allocated(device)
    )

    results = []
    all_latencies = []

    print("\n===== MEASURED INFERENCE =====")

    with torch.inference_mode():
        for name in IMAGE_NAMES:
            latencies = []
            captions = []

            for repetition in range(REPETITIONS):
                torch.cuda.synchronize()

                start = perf_counter()

                output = model.generate(
                    **prepared_images[name],
                    max_new_tokens=MAX_NEW_TOKENS,
                    do_sample=False,
                    num_beams=1,
                )

                torch.cuda.synchronize()

                elapsed_ms = (
                    perf_counter() - start
                ) * 1000

                caption = processor.decode(
                    output[0],
                    skip_special_tokens=True,
                )

                latencies.append(elapsed_ms)
                captions.append(caption)
                all_latencies.append(elapsed_ms)

                print(
                    f"{name} | Run {repetition + 1} | "
                    f"{elapsed_ms:.2f} ms | {caption}"
                )

            results.append({
                "image": name,
                "latencies_ms": latencies,
                "mean_ms": mean(latencies),
                "median_ms": median(latencies),
                "captions": captions,
                "captions_identical": len(set(captions)) == 1,
            })

    summary = {
        "timestamp": datetime.now().isoformat(),
        "model": MODEL_ID,
        "gpu": torch.cuda.get_device_name(device),
        "pytorch": torch.__version__,
        "transformers": transformers.__version__,
        "model_dtype": str(next(model.parameters()).dtype),
        "model_loading_seconds": loading_time,
        "warmup_iterations": WARMUP_ITERATIONS,
        "repetitions_per_image": REPETITIONS,
        "max_new_tokens": MAX_NEW_TOKENS,
        "total_inferences": len(all_latencies),
        "mean_latency_ms": mean(all_latencies),
        "median_latency_ms": median(all_latencies),
        "minimum_latency_ms": min(all_latencies),
        "maximum_latency_ms": max(all_latencies),
        "baseline_allocated_mib": baseline_memory,
        "peak_allocated_mib": mib(
            torch.cuda.max_memory_allocated(device)
        ),
        "peak_reserved_mib": mib(
            torch.cuda.max_memory_reserved(device)
        ),
        "images": results,
    }

    print("\n===== BENCHMARK SUMMARY =====")

    print(f"Total inferences: {len(all_latencies)}")
    print(f"Mean: {mean(all_latencies):.2f} ms")
    print(f"Median: {median(all_latencies):.2f} ms")
    print(f"Minimum: {min(all_latencies):.2f} ms")
    print(f"Maximum: {max(all_latencies):.2f} ms")

    print(
        "Peak allocated VRAM:",
        summary["peak_allocated_mib"],
        "MiB",
    )

    print(
        "Peak reserved VRAM:",
        summary["peak_reserved_mib"],
        "MiB",
    )

    consistent = sum(
        item["captions_identical"]
        for item in results
    )

    print(
        f"Caption consistency: "
        f"{consistent}/{len(IMAGE_NAMES)} images"
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    result_path = (
        RESULT_DIR / f"blip_benchmark_{timestamp}.json"
    )

    with result_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\nResults saved:", result_path)
    print("PASS: Benchmark completed.")


if __name__ == "__main__":
    main()
