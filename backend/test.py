

from pathlib import Path
from typing import Any
import os

os.environ["HF_HUB_OFFLINE"] = "1"


def parse_lerobot_v3(
    dataset_path: str,
    episode_index: int | None = None,
    max_frames: int | None = None,
) -> dict[str, Any]:
    """Parse a LeRobot v3 dataset using ``LeRobotDataset`` from the lerobot package.

    Args:
        dataset_path: Root path to the LeRobot v3 dataset directory.
        episode_index: Specific episode to load. If None, loads all episodes.
        max_frames: Maximum number of frames to load per episode.

    Returns:
        A dict containing dataset metadata and per-episode frame data.
    """
    import torch
    from lerobot.datasets import LeRobotDatasetMetadata, lerobot_dataset
    from lerobot.datasets.dataset_reader import DatasetReader

    root = Path(dataset_path).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Dataset path not found: {root}")


    try:
        # reader = LeRobotDataset(repo_id=root.name, root=str(root.absolute()),offline=True)
        metadata = LeRobotDatasetMetadata(repo_id=root.name, root=root, revision="v3.0")
        reader = DatasetReader(
            meta=metadata,
            root=root,
            episodes=metadata.episodes,
            tolerance_s=1e-4,
            video_backend=None,
            delta_timestamps=None,
            image_transforms=None
        )
        reader.try_load()
        reader.load_and_activate()
        
    except Exception as e:
        raise RuntimeError(
            f"Failed to load LeRobotDataset from '{root}': {e}"
        ) from e
    
    features = reader.get_features()
    
    # meta = reader._meta
    # features = reader.features

    # # Identify video / camera keys (these return large image tensors)
    # video_keys: set[str] = set()
    # if hasattr(meta, "video_keys"):
    #     video_keys = set(meta.video_keys)
    # elif hasattr(meta, "camera_keys"):
    #     video_keys = set(meta.camera_keys)

    # scalar_keys = [k for k in features if k not in video_keys]

    # # Tasks
    # tasks: list[dict[str, Any]] = []
    # if hasattr(meta, "tasks") and meta.tasks:
    #     for t in meta.tasks:
    #         if isinstance(t, dict):
    #             tasks.append(t)
    #         else:
    #             tasks.append({"task": str(t)})

    # # Build episodes
    # episodes_data: list[dict[str, Any]] = []
    # ep_indices: list[int] = dataset.episodes

    # for ep_idx in ep_indices:
    #     if episode_index is not None and ep_idx != episode_index:
    #         continue

    #     from_idx = dataset.episode_data_index["from"][ep_idx].item()
    #     to_idx = dataset.episode_data_index["to"][ep_idx].item()
    #     ep_length = to_idx - from_idx

    #     total = min(ep_length, max_frames) if max_frames else ep_length

    #     frames: list[dict[str, Any]] = []
    #     for i in range(from_idx, from_idx + total):
    #         raw = dataset[i]
    #         cleaned: dict[str, Any] = {}
    #         for key, val in raw.items():
    #             if key in video_keys:
    #                 continue
    #             if isinstance(val, torch.Tensor):
    #                 if val.numel() == 1:
    #                     cleaned[key] = val.item()
    #                 else:
    #                     cleaned[key] = val.tolist()
    #             elif isinstance(val, (int, float, str, bool)):
    #                 cleaned[key] = val
    #             else:
    #                 cleaned[key] = str(val)
    #         frames.append(cleaned)

    #     episodes_data.append({
    #         "episode_index": ep_idx,
    #         "length": ep_length,
    #         "frame_count": len(frames),
    #         "frames": frames,
    #     })

    return {
        "codebase_version": getattr(meta, "codebase_version", None),
        "fps": getattr(dataset, "fps", None),
        "total_episodes": dataset.num_episodes,
        "total_frames": dataset.num_frames,
        "features": features,
        "video_keys": list(video_keys),
        "scalar_keys": scalar_keys,
        "tasks": tasks,
        "episodes": episodes_data,
        "episode_count": len(episodes_data),
    }

if __name__ == "__main__":
    dataset_path = r"C:\GitHub\ykxggg\LeRobot_Visualizer_V2\backend\LeRobotData\s3_data"
    # data = parse_lerobot_v3(dataset_path)
    from lerobot_doctor.dataset_loader import load_dataset
    from lerobot_doctor.runner import run_checks, _get_all_checks, CheckResult, Severity, DiagnosticReport
    from lerobot_doctor.report import report_to_json

    dataset = load_dataset(dataset_path)
    print(dataset.episodes_data[0].columns["frames"])

    from utils import run_doctor_checks

    json_str = run_doctor_checks(dataset_path)
    print(json_str)   
