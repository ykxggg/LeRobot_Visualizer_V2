import json
import logging
import os
import traceback

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

logger = logging.getLogger("lerobot-visualizer-backend")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(thread)d] %(levelname)s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)


# --- Pydantic models ----------------------------------------------------------


class DatasetRef(BaseModel):
    repo_id: str | None = None
    revision: str | None = None
    local_path: str | None = None


class DoctorRequest(DatasetRef):
    max_episodes: int | None = None
    checks: str | None = None


# --- Pre-checks (run before lerobot-doctor checks) ---------------------------


def _pre_check_metadata(dataset) -> Any:
    from lerobot_doctor.runner import CheckResult, Severity

    result = CheckResult(name="metadata", severity=Severity.PASS)

    if dataset.info is None or not dataset.info.features:
        result.fail("No features found in dataset info")
        return result

    missing_dtype = []
    missing_shape = []
    for feat_name, feat_spec in dataset.info.features.items():
        if "dtype" not in feat_spec:
            missing_dtype.append(feat_name)
        if "shape" not in feat_spec:
            missing_shape.append(feat_name)

    if missing_dtype:
        result.fail(f"Features missing 'dtype': {missing_dtype}")
    if missing_shape:
        result.fail(f"Features missing 'shape': {missing_shape}")
    if not missing_dtype and not missing_shape:
        n_features = len(dataset.info.features)
        result.pass_(f"All {n_features} features have dtype and shape")

    return result


def _pre_check_file_format(dataset, target) -> Any:
    from lerobot_doctor.runner import CheckResult, Severity

    result = CheckResult(name="file_format", severity=Severity.PASS)
    return result


# --- FastAPI app --------------------------------------------------------------


app = FastAPI(title="LeRobot dataset visualizer — backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)




@app.get("/api/video/{episode_id}")
async def video_stream(episode_id: str, request: Request, camera: str = "up"):
    video_path = Path(r"C:\GitHub\ykxggg\LeRobot_Visualizer_V2\backend\media\episode_000000_fix.mp4")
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

    # headers = {
    #     "Accept-Ranges": "bytes",
    #     "Content-Length": str(file_size),
    #     "Content-Type": "video/mp4",
    # }
    # return StreamingResponse(file_like, headers=headers)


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
    if not (req.local_path or req.repo_id):
        raise HTTPException(status_code=400, detail="need local_path or repo_id")

    if req.local_path:
        target = str(Path(req.local_path).expanduser().resolve())
        if not Path(target).exists():
            raise HTTPException(status_code=404, detail=f"Dataset path not found: {target}")
    else:
        target = str(req.repo_id)

    try:
        from lerobot_doctor.dataset_loader import load_dataset
        from lerobot_doctor.runner import run_checks, _get_all_checks, CheckResult, Severity, DiagnosticReport
        from lerobot_doctor.report import report_to_json

        dataset = load_dataset(target, max_episodes=req.max_episodes)

        all_check_names = list(_get_all_checks().keys())
        if req.checks:
            check_names = [c.strip() for c in req.checks.split(",")]
        else:
            check_names = all_check_names

        results: list[CheckResult] = []

        format_result = _pre_check_file_format(dataset, target)
        if format_result.severity != Severity.PASS:
            results.append(format_result)
        else:
            pre_checks = {
                "metadata": _pre_check_metadata,
            }
            for name in check_names:
                try:
                    pre_check_result = None
                    if name in pre_checks:
                        pre_check_result = pre_checks[name](dataset)
                    if pre_check_result is not None and pre_check_result.severity != Severity.PASS:
                        results.append(pre_check_result)
                        continue
                    report = run_checks(dataset, checks=[name])
                    if report.results:
                        results.append(report.results[0])
                except Exception as check_err:
                    logger.warning("check '%s' failed (skipping): %s", name, check_err)
                    result = CheckResult(name=name, severity=Severity.FAIL)
                    result.fail(f"Check crashed: {check_err}")
                    results.append(result)

        final_report = DiagnosticReport(
            dataset_path=target,
            results=results,
        )
        if dataset.info is not None:
            final_report.codebase_version = getattr(dataset.info, "codebase_version", None)
            final_report.total_episodes = getattr(dataset.info, "total_episodes", None)
            final_report.total_frames = getattr(dataset.info, "total_frames", None)
            final_report.fps = getattr(dataset.info, "fps", None)
        json_str = report_to_json(final_report)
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
