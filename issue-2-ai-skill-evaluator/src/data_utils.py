"""Data loading and preprocessing helpers for rubric-based evaluation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from PIL import Image


VALID_ARTIFACT_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".txt", ".md"}
REQUIRED_RUBRIC_KEYS = {
    "rubric_version",
    "skill",
    "description",
    "levels",
    "artifact_types",
    "evaluation_modalities",
}


def load_artifact(path: str | Path) -> dict[str, Any]:
    """
    Load an artifact from disk and return a structured payload.

    Images are opened with Pillow and text files are loaded as UTF-8.
    """
    artifact_path = Path(path)
    if not artifact_path.exists():
        raise FileNotFoundError(f"Artifact not found: {artifact_path}")

    suffix = artifact_path.suffix.lower()
    if suffix not in VALID_ARTIFACT_SUFFIXES:
        raise ValueError(f"Unsupported artifact type: {suffix}")

    if suffix in {".txt", ".md"}:
        return {
            "artifact_id": artifact_path.stem,
            "type": "text",
            "content": artifact_path.read_text(encoding="utf-8"),
            "path": str(artifact_path),
        }

    image = Image.open(artifact_path).convert("RGB")
    return {
        "artifact_id": artifact_path.stem,
        "type": "image",
        "content": image,
        "path": str(artifact_path),
        "size": image.size,
    }


def validate_rubric(rubric_dict: dict[str, Any]) -> bool:
    """Validate a rubric dictionary against the expected scaffold schema."""
    missing_keys = REQUIRED_RUBRIC_KEYS.difference(rubric_dict)
    if missing_keys:
        raise ValueError(f"Rubric is missing required keys: {sorted(missing_keys)}")

    levels = rubric_dict["levels"]
    if not isinstance(levels, list) or not levels:
        raise ValueError("Rubric levels must be a non-empty list.")

    expected_scores = {1, 2, 3, 4}
    seen_scores = set()
    for level in levels:
        for key in ("score", "label", "descriptor"):
            if key not in level:
                raise ValueError(f"Rubric level is missing '{key}'.")
        seen_scores.add(level["score"])

    if seen_scores != expected_scores:
        raise ValueError(
            f"Rubric scores must cover {sorted(expected_scores)}; received {sorted(seen_scores)}."
        )

    return True


def prepare_dataset(artifacts_dir: str | Path, labels_csv: str | Path) -> pd.DataFrame:
    """
    Convert raw artifacts and labels into a training-ready tabular format.

    The labels CSV is expected to include:
    - artifact_id
    - skill
    - score
    """
    artifacts_root = Path(artifacts_dir)
    labels_path = Path(labels_csv)

    if not artifacts_root.exists():
        raise FileNotFoundError(f"Artifacts directory not found: {artifacts_root}")
    if not labels_path.exists():
        raise FileNotFoundError(f"Labels CSV not found: {labels_path}")

    labels_df = pd.read_csv(labels_path)
    required_columns = {"artifact_id", "skill", "score"}
    missing_columns = required_columns.difference(labels_df.columns)
    if missing_columns:
        raise ValueError(
            f"Labels CSV is missing required columns: {sorted(missing_columns)}"
        )

    artifact_records = []
    for file_path in artifacts_root.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in VALID_ARTIFACT_SUFFIXES:
            artifact_records.append(
                {
                    "artifact_id": file_path.stem,
                    "artifact_path": str(file_path),
                    "artifact_type": "text"
                    if file_path.suffix.lower() in {".txt", ".md"}
                    else "image",
                }
            )

    artifacts_df = pd.DataFrame(artifact_records)
    if artifacts_df.empty:
        raise ValueError("No supported artifact files were found in the provided directory.")

    dataset_df = labels_df.merge(artifacts_df, on="artifact_id", how="inner")
    if dataset_df.empty:
        raise ValueError("No labeled artifacts matched files in the artifacts directory.")

    return dataset_df.sort_values(["skill", "artifact_id"]).reset_index(drop=True)
