# 025.13 — Preserve the research dataset inventory
import hashlib
import json
from pathlib import Path
from datetime import datetime



BASE_DIR = Path(__file__).resolve().parents[1]

IMAGE_DIR = BASE_DIR / "assets/research_images/hands"
RESULT_DIR = BASE_DIR / "assets/research_results"

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def main():
    import cv2

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(
        path for path in IMAGE_DIR.iterdir()
        if path.is_file()
        and path.suffix.lower() in EXTENSIONS
    )

    records = []

    for path in files:
        image = cv2.imread(str(path))

        if image is None:
            raise RuntimeError(
                f"Unable to decode {path.name}"
            )

        height, width = image.shape[:2]

        records.append({
            "filename": path.name,
            "width": width,
            "height": height,
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(
                path.read_bytes()
            ).hexdigest(),
        })

        print(f"PASS: {path.name}")

    if not records:
        raise RuntimeError("No photographs found.")

    report = {
        "created_at": datetime.now().isoformat(),
        "total_images": len(records),
        "images": records,
    }

    output = RESULT_DIR / "hand_dataset_inventory.json"

    output.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\nTotal validated:", len(records))
    print("Inventory saved:", output)


if __name__ == "__main__":
    main()
