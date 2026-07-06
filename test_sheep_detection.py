from pathlib import Path
import time

import cv2
from ultralytics import YOLO


PROJECT_ROOT = Path(__file__).resolve().parent
INPUT_IMAGE = PROJECT_ROOT / "samples" / "sheep_pasture.jpg"
OUTPUT_DIR = PROJECT_ROOT / "app" / "static" / "results"
OUTPUT_IMAGE = OUTPUT_DIR / "sheep_detection_test.jpg"

SHEEP_CLASS_ID = 18
CONFIDENCE_THRESHOLD = 0.25


def main():
    if not INPUT_IMAGE.exists():
        raise FileNotFoundError(
            "Test image was not found. Save it as "
            f"{INPUT_IMAGE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading YOLOv8n model...")
    model = YOLO("yolov8n.pt")

    image = cv2.imread(str(INPUT_IMAGE))

    if image is None:
        raise ValueError(
            "OpenCV could not read the test image."
        )

    print("Processing image...")
    started_at = time.perf_counter()

    results = model.predict(
        source=image,
        classes=[SHEEP_CLASS_ID],
        conf=CONFIDENCE_THRESHOLD,
        verbose=False,
    )

    processing_time = time.perf_counter() - started_at
    result = results[0]

    sheep_count = (
        len(result.boxes)
        if result.boxes is not None
        else 0
    )

    confidences = (
        result.boxes.conf.cpu().tolist()
        if result.boxes is not None
        else []
    )

    average_confidence = (
        sum(confidences) / len(confidences)
        if confidences
        else 0
    )

    annotated_image = result.plot()

    saved = cv2.imwrite(
        str(OUTPUT_IMAGE),
        annotated_image,
    )

    if not saved:
        raise RuntimeError(
            "Could not save the processed image."
        )

    print()
    print(f"Detected sheep: {sheep_count}")
    print(
        "Average confidence: "
        f"{average_confidence:.2%}"
    )
    print(
        "Processing time: "
        f"{processing_time:.3f} seconds"
    )
    print(f"Result image: {OUTPUT_IMAGE}")


if __name__ == "__main__":
    main()