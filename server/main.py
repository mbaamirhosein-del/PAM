import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .analyzer import run_analysis_on_video


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"

for d in (STATIC_DIR, UPLOAD_DIR, OUTPUT_DIR):
    d.mkdir(parents=True, exist_ok=True)


def get_expected_password() -> str:
    return os.getenv("APP_PASSWORD", "demo123")


def require_password(x_password: Optional[str] = Header(None)):
    expected = get_expected_password()
    if expected and x_password != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")


app = FastAPI(title="Flocculation Analyzer")

# Allow same-origin by default; adjust if you deploy frontend separately
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/ping")
def ping(_: None = Depends(require_password)):
    return {"ok": True}


@app.post("/api/analyze")
async def analyze(
    _: None = Depends(require_password),
    left_label: str = Form("Left"),
    right_label: str = Form("Right"),
    start_time: float = Form(1.0),
    video: UploadFile = File(...),
):
    # Save upload
    job_id = uuid.uuid4().hex
    upload_suffix = Path(video.filename or f"{job_id}.mp4").suffix or ".mp4"
    upload_path = UPLOAD_DIR / f"{job_id}{upload_suffix}"

    with open(upload_path, "wb") as f:
        while True:
            chunk = await video.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)

    try:
        result = run_analysis_on_video(
            video_path=str(upload_path),
            start_time=float(start_time),
            left_label=left_label,
            right_label=right_label,
            output_base_dir=str(OUTPUT_DIR),
            job_name=job_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")

    if not result:
        raise HTTPException(status_code=400, detail="ROI detection failed. Please provide a clearer video.")

    # Map local paths to URLs
    def to_url(local_path: str) -> str:
        p = Path(local_path)
        # Expect structure: OUTPUT_DIR / job_id / filename
        return f"/files/{p.parent.name}/{p.name}"

    return {
        "job_id": job_id,
        "debug_image_url": to_url(result["debug_image_path"]),
        "analysis_video_url": to_url(result["analysis_video_path"]),
        "graph_url": to_url(result["graph_path"]),
        "time": result["time"],
        "level_left": result["level_left"],
        "level_right": result["level_right"],
    }


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


# Static mounts
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/files", StaticFiles(directory=str(OUTPUT_DIR)), name="files")

