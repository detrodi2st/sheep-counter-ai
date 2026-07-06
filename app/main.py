from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import (
    FastAPI,
    File,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import (
    get_history,
    initialize_database,
    save_processing_result,
)
from app.detector import detector
from app.reporting import build_history_workbook


PROJECT_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIRECTORY = PROJECT_ROOT / "app" / "static"
TEMPLATE_DIRECTORY = PROJECT_ROOT / "app" / "templates"
UPLOAD_DIRECTORY = STATIC_DIRECTORY / "uploads"
RESULT_DIRECTORY = STATIC_DIRECTORY / "results"

ALLOWED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
}

ALLOWED_VIDEO_EXTENSIONS = {
    ".mp4",
}

templates = Jinja2Templates(
    directory=TEMPLATE_DIRECTORY
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    UPLOAD_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )
    RESULT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    initialize_database()

    yield


app = FastAPI(
    title="Sheep Counter AI",
    description=(
        "AI web application for automatic sheep "
        "detection and counting on pasture images and videos."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIRECTORY),
    name="static",
)


@app.get(
    "/",
    include_in_schema=False,
)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
    )


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "ok"
    }


@app.post(
    "/api/process/image",
    tags=["Image processing"],
)
async def process_image(
    image: UploadFile = File(...),
):
    original_filename = image.filename or "uploaded_image"

    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported file type. "
                "Use JPG, JPEG, PNG or WEBP."
            ),
        )

    file_id = uuid4().hex

    stored_filename = f"{file_id}{extension}"
    result_filename = f"{file_id}_result.jpg"

    upload_path = (
        UPLOAD_DIRECTORY / stored_filename
    )
    result_path = (
        RESULT_DIRECTORY / result_filename
    )

    try:
        file_content = await image.read()

        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )

        upload_path.write_bytes(file_content)

        statistics = detector.process_image(
            input_path=upload_path,
            output_path=result_path,
        )

        history_id = save_processing_result(
            media_type="image",
            original_filename=original_filename,
            stored_filename=stored_filename,
            result_filename=result_filename,
            sheep_count=statistics["sheep_count"],
            average_confidence=statistics[
                "average_confidence"
            ],
            processing_time_seconds=statistics[
                "processing_time_seconds"
            ],
        )

    except HTTPException:
        raise

    except Exception as error:
        if upload_path.exists():
            upload_path.unlink()

        if result_path.exists():
            result_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=(
                "Image processing failed: "
                f"{str(error)}"
            ),
        ) from error

    return {
        "history_id": history_id,
        "media_type": "image",
        "original_filename": original_filename,
        "sheep_count": statistics["sheep_count"],
        "average_confidence": round(
            statistics["average_confidence"],
            4,
        ),
        "processing_time_seconds": round(
            statistics["processing_time_seconds"],
            3,
        ),
        "result_url": (
            f"/static/results/{result_filename}"
        ),
    }


@app.post(
    "/api/process/video",
    tags=["Video processing"],
)
async def process_video(
    video: UploadFile = File(...),
):
    original_filename = video.filename or "uploaded_video"

    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported file type. "
                "Use MP4 video files."
            ),
        )

    file_id = uuid4().hex

    stored_filename = f"{file_id}{extension}"
    result_filename = f"{file_id}_result.mp4"

    upload_path = (
        UPLOAD_DIRECTORY / stored_filename
    )
    result_path = (
        RESULT_DIRECTORY / result_filename
    )

    try:
        file_content = await video.read()

        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )

        upload_path.write_bytes(file_content)

        statistics = detector.process_video(
            input_path=upload_path,
            output_path=result_path,
        )

        history_id = save_processing_result(
            media_type="video",
            original_filename=original_filename,
            stored_filename=stored_filename,
            result_filename=result_filename,
            sheep_count=statistics[
                "max_sheep_count"
            ],
            average_confidence=statistics[
                "average_confidence"
            ],
            processing_time_seconds=statistics[
                "processing_time_seconds"
            ],
        )

    except HTTPException:
        raise

    except Exception as error:
        if upload_path.exists():
            upload_path.unlink()

        if result_path.exists():
            result_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=(
                "Video processing failed: "
                f"{str(error)}"
            ),
        ) from error

    return {
        "history_id": history_id,
        "media_type": "video",
        "original_filename": original_filename,
        "max_sheep_count": statistics[
            "max_sheep_count"
        ],
        "average_confidence": round(
            statistics["average_confidence"],
            4,
        ),
        "processing_time_seconds": round(
            statistics["processing_time_seconds"],
            3,
        ),
        "processed_frames": statistics[
            "processed_frames"
        ],
        "result_url": (
            f"/static/results/{result_filename}"
        ),
    }


@app.get(
    "/api/history",
    tags=["Processing history"],
)
def processing_history():
    return get_history()


@app.get(
    "/api/history/export/excel",
    tags=["Reports"],
)
def export_history_to_excel():
    history_items = get_history(limit=1000)

    workbook_file = build_history_workbook(
        history_items
    )

    return StreamingResponse(
        workbook_file,
        media_type=(
            "application/"
            "vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": (
                'attachment; '
                'filename="sheep_counter_history.xlsx"'
            )
        },
    )