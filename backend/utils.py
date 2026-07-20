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

def _quat_to_world(transl: "np.ndarray", quat_xyzw: list, camera_pos: "np.ndarray", direction: str = "forward") -> "np.ndarray":
    from scipy.spatial.transform import Rotation

    qx, qy, qz, qw = float(quat_xyzw[0]), float(quat_xyzw[1]), float(quat_xyzw[2]), float(quat_xyzw[3])
    rot = Rotation.from_quat([qx, qy, qz, qw])

    if direction == "inverse":
        rot = rot.inv()

    return rot.apply(transl) + camera_pos


def verify_hand_mano_consistency(root: Path, info: dict[str, Any], episodes_data: list[list[dict]], n_samples: int = 100, threshold_m: float = 0.05) -> dict[str, Any]:
    import numpy as np
    import random

    features = info.get("features", {})
    position_key = "base_0_camera/position"
    quat_key = "base_0_camera/quaternion_xyzw"
    DIRECTION_PROBE_FRAMES = 10

    results = {}

    for hand_side in ["left", "right"]:
        tracks_key = f"{hand_side}_hand/tracks"
        mano_key = f"observation.{hand_side}_hand_mano"

        tracks_spec = features.get(tracks_key)
        mano_spec = features.get(mano_key)
        if not tracks_spec or not mano_spec:
            results[f"{hand_side}_hand"] = {"error": f"Missing {tracks_key} or {mano_key}"}
            continue

        tracks_shape = tracks_spec.get("shape", [])
        mano_shape = mano_spec.get("shape", [])
        if not tracks_shape or not mano_shape:
            results[f"{hand_side}_hand"] = {"error": f"Missing shape for {tracks_key} or {mano_key}"}
            continue

        all_frames = []
        for episode in episodes_data:
            for frame in episode:
                tracks = frame.get(tracks_key)
                mano = frame.get(mano_key)
                pos = frame.get(position_key)
                quat = frame.get(quat_key)
                if tracks is None or mano is None or pos is None or quat is None:
                    continue
                if len(tracks) < tracks_shape[0] or len(mano) < mano_shape[0]:
                    continue
                if len(pos) < 4 or len(quat) < 5:
                    continue
                wrist_mano_camera = np.array([
                    float(mano[mano_shape[0] - 3]),
                    float(mano[mano_shape[0] - 2]),
                    float(mano[mano_shape[0] - 1])
                ])
                camera_position = np.array([float(pos[1]), float(pos[2]), float(pos[3])])
                quat_vals = [float(quat[1]), float(quat[2]), float(quat[3]), float(quat[4])]
                all_frames.append((tracks, wrist_mano_camera, camera_position, quat_vals))

        if not all_frames:
            results[f"{hand_side}_hand"] = {"error": "No valid frames found"}
            continue

        actual_samples = min(n_samples, len(all_frames))
        sampled = random.sample(all_frames, actual_samples)

        probe_n = min(DIRECTION_PROBE_FRAMES, len(sampled))
        forward_dists = []
        inverse_dists = []
        for i in range(probe_n):
            tracks, wrist_mano_camera, camera_position, quat_vals = sampled[i]
            wrist_tracks = np.array([float(tracks[1]), float(tracks[2]), float(tracks[3])])
            fwd_world = _quat_to_world(wrist_mano_camera, quat_vals, camera_position, "forward")
            inv_world = _quat_to_world(wrist_mano_camera, quat_vals, camera_position, "inverse")
            forward_dists.append(float(np.linalg.norm(wrist_tracks - fwd_world)))
            inverse_dists.append(float(np.linalg.norm(wrist_tracks - inv_world)))

        fwd_mean = sum(forward_dists) / len(forward_dists)
        inv_mean = sum(inverse_dists) / len(inverse_dists)
        best_direction = "forward" if fwd_mean <= inv_mean else "inverse"
        chosen_mean = fwd_mean if best_direction == "forward" else inv_mean

        distances = []
        per_frame_details = []

        for idx, (tracks, wrist_mano_camera, camera_position, quat_vals) in enumerate(sampled):
            wrist_tracks = np.array([float(tracks[1]), float(tracks[2]), float(tracks[3])])
            wrist_mano_world = _quat_to_world(wrist_mano_camera, quat_vals, camera_position, best_direction)

            dist = float(np.linalg.norm(wrist_tracks - wrist_mano_world))
            distances.append(dist)

            if idx < 5:
                per_frame_details.append({
                    "sample_index": idx,
                    "tracks_wrist": [round(float(wrist_tracks[0]), 6), round(float(wrist_tracks[1]), 6), round(float(wrist_tracks[2]), 6)],
                    "mano_wrist_camera": [round(float(wrist_mano_camera[0]), 6), round(float(wrist_mano_camera[1]), 6), round(float(wrist_mano_camera[2]), 6)],
                    "mano_wrist_world": [round(float(wrist_mano_world[0]), 6), round(float(wrist_mano_world[1]), 6), round(float(wrist_mano_world[2]), 6)],
                    "camera_pos": [round(float(camera_position[0]), 6), round(float(camera_position[1]), 6), round(float(camera_position[2]), 6)],
                    "euclidean_distance_m": round(dist, 6),
                })

        mean_dist = sum(distances) / len(distances)
        max_dist = max(distances)
        min_dist = min(distances)
        std_dist = (sum((d - mean_dist) ** 2 for d in distances) / len(distances)) ** 0.5
        pass_fail = "PASS" if mean_dist <= threshold_m else "FAIL"

        results[f"{hand_side}_hand"] = {
            "n_sampled_frames": actual_samples,
            "total_valid_frames": len(all_frames),
            "quat_direction": best_direction,
            "quat_direction_probe": {
                "probe_frames": probe_n,
                "forward_mean_m": round(fwd_mean, 6),
                "inverse_mean_m": round(inv_mean, 6),
                "chosen": best_direction,
            },
            "mean_distance_m": round(mean_dist, 6),
            "max_distance_m": round(max_dist, 6),
            "min_distance_m": round(min_dist, 6),
            "std_distance_m": round(std_dist, 6),
            "threshold_m": threshold_m,
            "verdict": pass_fail,
            "verdict_detail": f"Mean distance {mean_dist*100:.2f}cm {'<=' if pass_fail == 'PASS' else '>'} {threshold_m*100:.0f}cm threshold",
            "first_5_frames": per_frame_details,
        }

    overall_verdict = "PASS"
    failure_reasons = []
    for hand_side in ["left", "right"]:
        key = f"{hand_side}_hand"
        r = results.get(key, {})
        if r.get("verdict") == "FAIL":
            overall_verdict = "FAIL"
            failure_reasons.append(f"{key}: mean distance {r.get('mean_distance_m', '?')}m exceeds {threshold_m}m threshold")
        elif "error" in r:
            overall_verdict = "ERROR"
            failure_reasons.append(f"{key}: {r['error']}")

    summary = {
        "check_name": "hand_tracks_vs_mano_consistency",
        "description": "Verify that hand tracks wrist position (world frame) matches MANO transl (camera frame) after transforming with per-frame camera pose. Uses scipy.spatial.transform.Rotation and probes both forward (rot.apply) and inverse (rot.inv().apply) directions to auto-detect the correct quaternion convention.",
        "method": f"Random sample {n_samples} frames. Probe first 10 frames with both forward/inverse rotation, pick direction with smaller mean distance. Transform MANO transl via: world = quat_apply(transl) + camera_position. Compute Euclidean distance against tracks[1:4] (wrist). Fail if mean > {threshold_m*100:.0f}cm.",
        "coordinate_note": "MANO transl is in per-frame camera local coords. base_0_camera/quaternion_xyzw + base_0_camera/position define head pose. extinsics (I₄) is fixed mount frame. Both forward and inverse quaternion directions are probed to handle left-handed vs right-handed convention.",
        "overall_verdict": overall_verdict,
        "threshold_m": threshold_m,
        "failure_reasons": failure_reasons,
        "per_hand": results,
    }

    return summary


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
    summery = verify_hand_mano_consistency(root, res["info"], res["episodes_data"])
    with open(root.parent / "summary.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(summery, ensure_ascii=False, indent=2))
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