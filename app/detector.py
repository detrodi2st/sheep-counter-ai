from pathlib import Path
import subprocess
import time

import cv2
import imageio_ffmpeg
from ultralytics import YOLO


SHEEP_CLASS_ID = 18
CONFIDENCE_THRESHOLD = 0.25


class SheepDetector:
    def __init__(self):
        self.model = None

    def load_model(self):
        if self.model is None:
            self.model = YOLO("yolov8n.pt")

        return self.model

    def process_image(
        self,
        input_path: Path,
        output_path: Path,
    ):
        image = cv2.imread(str(input_path))

        if image is None:
            raise ValueError(
                "OpenCV could not read the uploaded image."
            )

        model = self.load_model()

        started_at = time.perf_counter()

        results = model.predict(
            source=image,
            classes=[SHEEP_CLASS_ID],
            conf=CONFIDENCE_THRESHOLD,
            verbose=False,
        )

        processing_time = (
            time.perf_counter() - started_at
        )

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
            str(output_path),
            annotated_image,
        )

        if not saved:
            raise RuntimeError(
                "Could not save the processed image."
            )

        return {
            "sheep_count": sheep_count,
            "average_confidence": average_confidence,
            "processing_time_seconds": processing_time,
        }

    def process_video(
        self,
        input_path: Path,
        output_path: Path,
    ):
        capture = cv2.VideoCapture(
            str(input_path)
        )

        if not capture.isOpened():
            raise ValueError(
                "OpenCV could not read the uploaded video."
            )

        frame_width = int(
            capture.get(
                cv2.CAP_PROP_FRAME_WIDTH
            )
        )
        frame_height = int(
            capture.get(
                cv2.CAP_PROP_FRAME_HEIGHT
            )
        )
        frames_per_second = capture.get(
            cv2.CAP_PROP_FPS
        )

        if frame_width <= 0 or frame_height <= 0:
            capture.release()

            raise ValueError(
                "The video has invalid frame dimensions."
            )

        if (
            frames_per_second <= 0
            or frames_per_second > 120
        ):
            frames_per_second = 25.0

        temporary_video = output_path.with_suffix(
            ".avi"
        )

        codec = cv2.VideoWriter_fourcc(
            *"MJPG"
        )

        writer = cv2.VideoWriter(
            str(temporary_video),
            codec,
            frames_per_second,
            (frame_width, frame_height),
        )

        if not writer.isOpened():
            capture.release()

            raise RuntimeError(
                "Could not create the temporary video."
            )

        model = self.load_model()

        started_at = time.perf_counter()

        processed_frames = 0
        max_sheep_count = 0
        all_confidences = []

        while True:
            success, frame = capture.read()

            if not success:
                break

            results = model.predict(
                source=frame,
                classes=[SHEEP_CLASS_ID],
                conf=CONFIDENCE_THRESHOLD,
                verbose=False,
            )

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

            all_confidences.extend(confidences)

            max_sheep_count = max(
                max_sheep_count,
                sheep_count,
            )

            annotated_frame = result.plot()

            writer.write(annotated_frame)

            processed_frames += 1

        capture.release()
        writer.release()

        processing_time = (
            time.perf_counter() - started_at
        )

        if processed_frames == 0:
            if temporary_video.exists():
                temporary_video.unlink()

            raise ValueError(
                "The uploaded video does not contain readable frames."
            )

        ffmpeg_executable = (
            imageio_ffmpeg.get_ffmpeg_exe()
        )

        command = [
            ffmpeg_executable,
            "-y",
            "-i",
            str(temporary_video),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output_path),
        ]

        try:
            completed_process = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
            )

            if completed_process.returncode != 0:
                raise RuntimeError(
                    "FFmpeg could not encode the video: "
                    f"{completed_process.stderr[-500:]}"
                )
        finally:
            if temporary_video.exists():
                temporary_video.unlink()

        average_confidence = (
            sum(all_confidences)
            / len(all_confidences)
            if all_confidences
            else 0
        )

        return {
            "max_sheep_count": max_sheep_count,
            "average_confidence": average_confidence,
            "processing_time_seconds": processing_time,
            "processed_frames": processed_frames,
        }


detector = SheepDetector()