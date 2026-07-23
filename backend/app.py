import json
import logging
import os
import traceback

from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
import threading

logger = logging.getLogger(__name__)


# --- Pydantic models ----------------------------------------------------------


class DatasetRef(BaseModel):
    repo_id: str | None = None
    revision: str | None = None
    local_path: str | None = None


class DoctorRequest(DatasetRef):
    max_episodes: int | None = None
    checks: str | None = None


class ParseRequest(BaseModel):
    path: str


app = FastAPI(title="LeRobot dataset visualizer — backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

global_store: dict[str, Any] = {}
store_lock = threading.Lock()

def store_get(key: str) -> Any | None:
    with store_lock:
        return global_store.get(key, None)


def store_set(key: str, value: Any) -> None:
    with store_lock:
        global_store[key] = value


@app.post("/api/parse")
def parse_dataset(req: ParseRequest) -> JSONResponse:
    logger.info(f"parse_dataset req:{req}")
    root = Path(req.path).expanduser().resolve()
    if not root.exists():
        raise HTTPException(status_code=404, detail=f"Dataset path not found: {root}")

    from utils import parse_lerobot
    try:
        data = parse_lerobot(root)
    except Exception as e:
        logger.error("parse_lerobot error: %s", e)
        raise HTTPException(status_code=500, detail=f"parse_lerobot error: {e}")
    
    store_set("root", str(root))
    for i, meta in enumerate(data["episodes_meta"]):
        store_set(str(i), meta["video"])

    return JSONResponse(data)


@app.get("/api/video/{episode_id}")
async def video_stream(episode_id: str, request: Request, camera: str = "up"):
    root = Path(store_get("root"))
    if not root.exists():
        raise HTTPException(status_code=404, detail="Dataset path not found")
    episode_meta = store_get(episode_id)
    if not episode_meta:
        raise HTTPException(status_code=404, detail="Episode not found")
    camera_info = episode_meta[camera]
    if not camera_info:
        raise HTTPException(status_code=404, detail=f"Camera {camera} not found")
    video_path = root / camera_info["path"]
    logger.info(f"video_path:{video_path}")
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Video not found")
    file_size = os.path.getsize(video_path)

    range_header = request.headers.get("range")
    if not range_header:
        raise HTTPException(status_code=416, headers={"Accept-Ranges": "bytes"})

    logger.info(f"range_header:{range_header}")
    # 2. 解析 Range 头 (例如: "bytes=1000-2000")
    try:
        start, end = range_header.replace("bytes=", "").split("-")
        start = int(start)
        end = int(end) if end else file_size - 1
        end = min(end, file_size - 1)  # 防止超出文件大小
        if start > end or start < 0:
            raise ValueError
    except (ValueError, IndexError):
        raise HTTPException(status_code=416, headers={"Content-Range": f"bytes */{file_size}"})

    content_length = end - start + 1

    # 3. 构造部分内容的响应
    def iterfile_chunked():
        with open(video_path, mode="rb") as f:
            f.seek(start)
            remaining = content_length
            while remaining > 0:
                # 每次读取 1MB 数据块
                chunk_size = min(1024 * 1024, remaining)
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                logger.info(f"Read {len(chunk)} bytes from {start} to {end}")
                yield chunk
                remaining -= len(chunk)

    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
        "Content-Type": "video/mp4",
    }
    return StreamingResponse(
        iterfile_chunked(),
        status_code=206,
        headers=headers
    )


@app.get("/api/health")
def health() -> JSONResponse:
    return JSONResponse(
        {
            "ok": True,
            "service": "lerobot-visualizer-backend",
        }
    )


@app.post("/api/doctor")
def run_doctor(req: DoctorRequest) -> JSONResponse:
    logger.info(f"run_doctor req:{req}")
    if not (req.local_path or req.repo_id):
        raise HTTPException(status_code=400, detail="need local_path or repo_id")

    if req.local_path:
        target = str(Path(req.local_path).expanduser().resolve())
        if not Path(target).exists():
            raise HTTPException(status_code=404, detail=f"Dataset path not found: {target}")
    else:
        target = str(req.repo_id)

    try:
        from utils import run_doctor_checks
        json_str = run_doctor_checks(target, req.checks)
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="lerobot-doctor not installed. Run: pip install lerobot-doctor",
        )
    except Exception as e:
        logger.error("lerobot-doctor error: %s", e)
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"lerobot-doctor error: {e}\n{traceback.format_exc()}",
        )

    return JSONResponse(json.loads(json_str))
