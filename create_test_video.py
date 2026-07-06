from pathlib import Path

import cv2


PROJECT_ROOT = Path(__file__).resolve().parent
INPUT_IMAGE = PROJECT_ROOT / "samples" / "sheep_pasture.jpg"
OUTPUT_VIDEO = PROJECT_ROOT / "samples" / "sheep_pasture.mp4"

FRAMES_PER_SECOND = 5
DURATION_SECONDS = 3


def main():
    image = cv2.imread(str(INPUT_IMAGE))

    if image is None:
        raise FileNotFoundError(
            f"Image was not found: {INPUT_IMAGE}"
        )

    height, width = image.shape[:2]

    codec = cv2.VideoWriter_fourcc(*"mp4v")

    writer = cv2.VideoWriter(
        str(OUTPUT_VIDEO),
        codec,
        FRAMES_PER_SECOND,
        (width, height),
    )

    if not writer.isOpened():
        raise RuntimeError(
            "Could not create the test video."
        )

    total_frames = (
        FRAMES_PER_SECOND * DURATION_SECONDS
    )

    for _ in range(total_frames):
        writer.write(image)

    writer.release()

    print(
        "Test video created successfully: "
        f"{OUTPUT_VIDEO}"
    )
    print(f"Frames: {total_frames}")


if __name__ == "__main__":
    main()