import json
from pathlib import Path
from typing import Any
import os
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(thread)d] %(levelname)s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)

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

def _pre_check_v3_directory_structure(target: str) -> Any:
    from lerobot_doctor.runner import CheckResult, Severity
    from pathlib import Path

    result = CheckResult(name="v3_directory_structure", severity=Severity.PASS)
    root = Path(target).expanduser().resolve()

    if not root.exists():
        result.fail(f"Dataset path not found: {root}")
        return result

    issues = []

    # 1. Check info.json exists and codebase_version is v3.0
    info_path = root / "meta" / "info.json"
    if not info_path.exists():
        issues.append("Missing meta/info.json")
    else:
        import json
        try:
            with open(info_path) as f:
                info = json.load(f)
            if info.get("codebase_version") != "v3.0":
                issues.append(
                    f"codebase_version is '{info.get('codebase_version')}', expected 'v3.0'"
                )
        except Exception as e:
            issues.append(f"Cannot parse meta/info.json: {e}")

    # 2. Check data/ uses v3 naming (file-*.parquet not episode_*.parquet)
    data_root = root / "data"
    if not data_root.exists():
        issues.append("Missing data/ directory")
    else:
        v2_files = list(data_root.rglob("episode_*.parquet"))
        v3_files = list(data_root.rglob("file-*.parquet"))
        if v2_files:
            issues.append(
                f"data/ uses v2 naming (episode_*.parquet), should be file-*.parquet"
            )
        if not v3_files:
            issues.append("data/ contains no file-*.parquet files")

    # 3. Check meta/episodes/ directory exists with v3 layout
    episodes_dir = root / "meta" / "episodes"
    if not episodes_dir.exists():
        issues.append(
            "Missing meta/episodes/ directory (v3 standard: episodes go under meta/episodes/)"
        )
    else:
        ep_files = list(episodes_dir.rglob("file-*.parquet"))
        if not ep_files:
            issues.append("meta/episodes/ contains no file-*.parquet files")

    # 4. Check tasks file (jsonl preferred, parquet also acceptable)
    tasks_jsonl = root / "meta" / "tasks.jsonl"
    tasks_parquet = root / "meta" / "tasks.parquet"
    if not tasks_jsonl.exists() and not tasks_parquet.exists():
        issues.append("Missing meta/tasks.jsonl or meta/tasks.parquet")

    # 5. Check videos/ uses v3 naming (file-*.mp4 not episode_*.mp4)
    videos_root = root / "videos"
    if not videos_root.exists():
        issues.append("Missing videos/ directory")
    else:
        v2_videos = list(videos_root.rglob("episode_*.mp4"))
        v3_videos = list(videos_root.rglob("file-*.mp4"))
        if v2_videos:
            issues.append(
                f"videos/ uses v2 naming (episode_*.mp4), should be file-*.mp4"
            )
        if not v3_videos:
            issues.append("videos/ contains no file-*.mp4 files")

    if issues:
        result.fail("; ".join(issues))
    else:
        result.pass_("Directory structure follows LeRobot v3 standard")

    return result


def _pre_check_file_format(dataset, target) -> Any:
    return _pre_check_v3_directory_structure(target)


def run_doctor_checks(target:str, checks:str | None = None) ->str:
    from lerobot_doctor.dataset_loader import load_dataset
    from lerobot_doctor.runner import run_checks, _get_all_checks, CheckResult, Severity, DiagnosticReport
    from lerobot_doctor.report import report_to_json

    dataset = load_dataset(target)

    all_check_names = list(_get_all_checks().keys())
    if checks:
        check_names = [c.strip() for c in checks.split(",")]
    else:
        check_names = all_check_names

    results: list[CheckResult] = []

    format_result = _pre_check_file_format(dataset, target)
    results.append(format_result)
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
    return json_str



    
def parse_lerobot_dataset_info(root: Path) -> tuple[dict[str, Any], list[str]]:
    info_path = root / "meta" / "info.json"
    errors: list[str] = []

    try:
        with open(info_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}, [f"info.json not found at {info_path}"]
    except json.JSONDecodeError as e:
        return {}, [f"info.json is not valid JSON: {e}"]
    except Exception as e:
        return {}, [f"Failed to read info.json: {e}"]

    required_keys = [
        "data_path",
        "video_path",
        "features",
        "total_episodes",
        "total_frames",
        "total_tasks",
        "total_videos"
    ]
    for key in required_keys:
        if key not in data:
            errors.append(f"Missing required key '{key}' in info.json")

    features: dict = data.get("features", {})

    columns_to_read, _ = get_columns_to_read(features)
    data['columns']=columns_to_read

    return data, errors

def parse_lerobot_dataset_episodes_meta(root: Path, info: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    import pyarrow.parquet as pq

    ep_path = root / "meta" / "episodes.parquet"
    errors: list[str] = []
    video_path_pattern = info.get("video_path")
    try:
        pf = pq.ParquetFile(ep_path)
    except FileNotFoundError:
        return {}, [f"episodes.parquet not found at {ep_path}"]
    except Exception as e:
        return {}, [f"Failed to read episodes.parquet: {e}"]

    table = pf.read()
    data = table.to_pylist()

    video_keys = []
    for feat_name, feat_spec in info.get("features", {}).items():
        if isinstance(feat_spec, dict) and feat_spec.get("dtype") == "video":
            video_keys.append(feat_name)

    for row in data:
        row.setdefault("data",{})["chunk_index"]=row["data/chunk_index"]
        row["data"]["file_index"]=row["data/file_index"]
        row["video"]={}
        for video_key in video_keys:
            camera_name = video_key.split("/")[0]
            chunk_index=row[f"videos/{video_key}/chunk_index"]
            file_index=row[f"videos/{video_key}/file_index"]
            row["video"].setdefault(camera_name,{})
            row["video"][camera_name]["path"]=video_path_pattern.format(video_key=video_key, chunk_index=chunk_index, file_index=file_index)
            row["video"][camera_name]["chunk_index"]=chunk_index
            row["video"][camera_name]["file_index"]=file_index
            row["video"][camera_name]["from_timestamp"]=row[f"videos/{video_key}/from_timestamp"]
            row["video"][camera_name]["to_timestamp"]=row[f"videos/{video_key}/to_timestamp"]

    if not data:
        return {}, ["episodes.parquet is empty"]

    schema_names = table.column_names
    required_cols = ["episode_index"]
    for col in required_cols:
        if col not in schema_names:
            errors.append(f"Missing required column '{col}' in episodes.parquet")

    return data, errors

def _convert_value_by_dtype(val: Any, col_dtype: str, col_shape: list[int]) -> Any:
    import numpy as np

    if isinstance(val, (list, tuple)):
        if col_shape == [1]:
            return val[0] if val else None
        if len(col_shape) > 1:
            try:
                return np.array(val).reshape(col_shape).tolist()
            except Exception:
                return list(val)
        return list(val)
    return val

def get_columns_to_read(features: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
    columns_to_read = []
    col_specs = {}
    for col_name, col_spec in features.items():
        if isinstance(col_spec, dict) and "dtype" in col_spec and "shape" in col_spec:
            if col_spec["dtype"] != "video":
                col_specs[col_name] = col_spec
                columns_to_read.append(col_name)
    return columns_to_read, col_specs


def parse_lerobot_dataset_episodes_data(root: Path, info: dict[str, Any], meta: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    import pyarrow.parquet as pq

    errors: list[str] = []
    data_path_pattern = info.get("data_path", "")
    features: dict = info.get("features", {})

    columns_to_read, col_specs = get_columns_to_read(features)

    all_data = []
    for episode in meta:
        try:
            episode_index = episode.get("episode_index")
            chunk_index = episode.get("data").get("chunk_index")
            file_index = episode.get("data").get("file_index")
        except KeyError:
            errors.append(f"Episode {episode_index}: missing required keys in data")
            continue

        try:
            rel_path = data_path_pattern.format(chunk_index=chunk_index, file_index=file_index)
        except (KeyError, ValueError) as e:
            errors.append(f"Episode {episode_index}: failed to format data_path '{data_path_pattern}': {e}")
            continue

        parquet_path = root / rel_path
        try:
            pf = pq.ParquetFile(parquet_path)
        except FileNotFoundError:
            errors.append(f"Episode {episode_index}: data file not found at {parquet_path}")
            continue
        except Exception as e:
            errors.append(f"Episode {episode_index}: failed to read {parquet_path}: {e}")
            continue

        converted_records = []
        for rg_idx in range(pf.num_row_groups):
            table = pf.read_row_group(rg_idx, columns=columns_to_read)
            for row in table.to_pylist():
                converted = {}
                for col_name in columns_to_read:
                    spec = col_specs.get(col_name)
                    if spec:
                        converted[col_name] = _convert_value_by_dtype(row[col_name], spec["dtype"], spec["shape"])
                    else:
                        converted[col_name] = row[col_name]
                converted_records.append(converted)

        all_data.append(converted_records)

    if not all_data and not errors:
        errors.append("No episode data was successfully loaded")

    if len(all_data) != info.get("total_episodes", 0):
        errors.append(f"Total episodes in data ({len(all_data)}) does not match total episodes in info ({info.get('total_episodes', 0)})")

    return all_data, errors

def parse_lerobot_tasks_meta(root: Path) -> tuple[dict[str, Any], list[str]]:
    import pandas as pd

    tasks_path = root / "meta" / "tasks.parquet"
    errors: list[str] = []

    try:
        df = pd.read_parquet(tasks_path)
    except FileNotFoundError:
        return {}, [f"tasks.parquet not found at {tasks_path}"]
    except Exception as e:
        return {}, [f"Failed to read tasks.parquet: {e}"]

    if df.empty:
        return {}, ["tasks.parquet is empty"]

    required_cols = ["task_index", "task"]
    for col in required_cols:
        if col not in df.columns:
            errors.append(f"Missing required column '{col}' in tasks.parquet")
            return df.to_dict(orient="records"), errors

    records = df.to_dict(orient="records")

    return records, errors


def check_lerobot_video(root: Path, info: dict[str, Any], episodes_meta: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    import av

    video_paths: list[str] = []
    errors: list[str] = []

    video_keys = []
    for feat_name, feat_spec in info.get("features", {}).items():
        if isinstance(feat_spec, dict) and feat_spec.get("dtype") == "video":
            video_keys.append(feat_name)

    if not video_keys:
        return [], ["No video feature found in info.json"]

    video_path_pattern = info.get("video_path")
    fps = info.get("fps")

    for episode in episodes_meta:
        for video_key in video_keys:
            try:
                episode_index = episode.get("episode_index")
                chunk_index = episode.get(f"videos/{video_key}/chunk_index")
                file_index = episode.get(f"videos/{video_key}/file_index")
            except KeyError:
                errors.append(f"Episode {episode_index}: missing required keys in video metadata")
                continue
            expected_frames = episode.get("length")

            try:
                rel_path = video_path_pattern.format(video_key=video_key, chunk_index=chunk_index, file_index=file_index)
            except (KeyError, ValueError) as e:
                errors.append(f"Episode {episode_index}: failed to format video path: {e}")
                continue

            video_path = root / rel_path
            if not video_path.exists():
                errors.append(f"Episode {episode_index}: video not found at {video_path}")
                continue

            video_paths.append(str(video_path))

            try:
                with av.open(str(video_path)) as container:
                    vstream = container.streams.video[0]
                    actual_frames = vstream.frames
                    if vstream.duration is not None and vstream.time_base is not None:
                        actual_duration = float(vstream.duration * vstream.time_base)
                    else:
                        actual_duration = container.duration / 1e6 if container.duration else None
            except Exception as e:
                errors.append(f"Episode {episode_index}: failed to read video info from {video_path}: {e}")
                continue

            if actual_frames is not None and actual_frames > 0 and expected_frames is not None:
                if actual_frames != expected_frames:
                    errors.append(
                        f"Episode {episode_index}: frame count mismatch "
                        f"(actual={actual_frames}, expected={expected_frames})"
                    )

            if fps is not None and actual_duration is not None and expected_frames is not None:
                expected_duration = expected_frames / fps
                if abs(actual_duration - expected_duration) > 1.0 / fps:
                    errors.append(
                        f"Episode {episode_index}: duration mismatch "
                        f"(actual={actual_duration:.2f}s, expected≈{expected_duration:.2f}s)"
                    )

    return video_paths, errors



def parse_lerobot(root: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "name": root.name,
        "root": str(root),
        "info": {},
        "episodes_meta": [],
        "episodes_data": [],
        "tasks": [],
        "errors": [],
    }

    info, errs = parse_lerobot_dataset_info(root)
    result["errors"].extend(errs)
    result["info"] = info

    if not errs:
        meta, errs = parse_lerobot_dataset_episodes_meta(root, info)
        result["errors"].extend(errs)
        result["episodes_meta"] = meta

        data, errs = parse_lerobot_dataset_episodes_data(root, info, meta)
        result["errors"].extend(errs)
        result["episodes_data"] = data

    task_records, errs = parse_lerobot_tasks_meta(root)
    result["errors"].extend(errs)
    result["tasks"] = task_records

    _, errs = check_lerobot_video(root, info, meta)
    result["errors"].extend(errs)

    return result

def cac_hand_move_speed(lerobot_data: dict[str, Any]) -> dict[str, Any]:
    episodes_data = lerobot_data.get("episodes_data", [])

    result = {}

    for hand_side in ["left", "right"]:
        tracks_key = f"{hand_side}_hand/tracks"
        action_key = f"action.{hand_side}_hand_tracks"

        X_speed = []
        Y_speed = []

        for episode in episodes_data:
            n_frames = len(episode)
            for frame_idx, frame in enumerate(episode):
                is_last_frame = (frame_idx == n_frames - 1)

                current_tracks = frame.get(tracks_key, [])
                action_tracks = frame.get(action_key, [])

                if is_last_frame or not current_tracks or not action_tracks or len(current_tracks) < 64 or len(action_tracks) < 63:
                    X_speed.append(None)
                    Y_speed.append(None)
                    continue

                current_x = [current_tracks[1 + 3 * i] for i in range(21)]
                current_y = [current_tracks[2 + 3 * i] for i in range(21)]

                action_x = [action_tracks[3 * i] for i in range(21)]
                action_y = [action_tracks[1 + 3 * i] for i in range(21)]

                dx = sum(a - c for a, c in zip(action_x, current_x)) / 21
                dy = sum(a - c for a, c in zip(action_y, current_y)) / 21

                X_speed.append(dx)
                Y_speed.append(dy)

        result[f"{hand_side}_hand"] = {
            "X_speed": X_speed,
            "Y_speed": Y_speed
        }

    return result

def check_hand_move_speed(speed_data: dict[str, Any]) -> list[str]:
    import math

    errors: list[str] = []
    MAX_SPEED_PER_FRAME = 0.05
    MAX_SPEED_JUMP = 0.03

    for hand_side in ["left_hand", "right_hand"]:
        hand_data = speed_data.get(hand_side)
        if not hand_data:
            errors.append(f"{hand_side}: missing speed data")
            continue

        for axis in ["X_speed", "Y_speed"]:
            values = hand_data.get(axis, [])
            if not values:
                errors.append(f"{hand_side}/{axis}: empty speed array")
                continue

            valid_values = []
            for i, v in enumerate(values):
                if v is None:
                    continue
                if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                    errors.append(f"{hand_side}/{axis}[{i}]: NaN or Inf detected")
                    continue
                valid_values.append((i, v))

            if values[-1] is not None:
                errors.append(f"{hand_side}/{axis}: last frame speed should be None (action is zero-padded), got {values[-1]}")

            for i, v in valid_values:
                if abs(v) > MAX_SPEED_PER_FRAME:
                    errors.append(f"{hand_side}/{axis}[{i}]: speed {v:.6f} exceeds max {MAX_SPEED_PER_FRAME} m/frame")

            for k in range(1, len(valid_values)):
                prev_idx, prev_v = valid_values[k - 1]
                curr_idx, curr_v = valid_values[k]
                if curr_idx - prev_idx == 1:
                    jump = abs(curr_v - prev_v)
                    if jump > MAX_SPEED_JUMP:
                        errors.append(
                            f"{hand_side}/{axis}[{curr_idx}]: speed jump {jump:.6f} "
                            f"(from {prev_v:.6f} to {curr_v:.6f}) exceeds max {MAX_SPEED_JUMP} m/frame"
                        )

    return errors

if __name__ == "__main__":
    dataset_path = r"C:\GitHub\ykxggg\LeRobot_Visualizer_V2\backend\LeRobotData\s3_data"
    root = Path(dataset_path).expanduser().resolve()
    res = parse_lerobot(root)

    # result = cac_hand_move_speed(res)
    # errors = check_hand_move_speed(result)
    # print(errors)
    errors = run_doctor_checks(str(root))
    output_path = root.parent / "check.json"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(errors)
    print(f"output to path")

    # for i in range(len(res["episodes_data"])):
    #     res["episodes_data"][i] = res["episodes_data"][i][:2]

    # output_path = root.parent / "parse_result.json"
    # with open(output_path, "w", encoding="utf-8") as f:
    #     json.dump(res, f, ensure_ascii=False, indent=2)
    # print(f"Result saved to {output_path}")