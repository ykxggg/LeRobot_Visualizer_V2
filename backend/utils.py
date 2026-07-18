from typing import Any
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
    return json_str

def parse_lerobot(
    dataset_path: str
) -> dict[str, Any]:
    from lerobot_doctor.dataset_loader import load_dataset
    dataset = load_dataset(dataset_path)
    return {
        "name": dataset.root.name,
        "root": dataset.root,
        "info": dataset.info,
        "episodes_meta": dataset.episodes_meta,
        "episodes_data": dataset.episodes_data,
        "tasks": dataset.tasks,
    }