"""Configuration and data structures for the pose-to-model pipeline."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List

POSE_NAMES = [
    "front_view",
    "back_view",
    "side_view_left",
    "side_view_right",
    "arms_open_front_view",
]


@dataclass(frozen=True)
class PoseImages:
    """Container for the canonical five photos required by the pipeline."""

    images: Dict[str, Path]

    @classmethod
    def from_paths(cls, mapping: Dict[str, Path]) -> "PoseImages":
        missing = [pose for pose in POSE_NAMES if pose not in mapping]
        if missing:
            raise ValueError(f"Missing pose images for: {', '.join(missing)}")
        normalized = {pose: mapping[pose].expanduser().resolve() for pose in POSE_NAMES}
        return cls(normalized)

    def validate(self) -> None:
        """Ensure that the image files exist and are accessible."""
        missing: List[str] = []
        for pose, path in self.images.items():
            if not path.exists():
                missing.append(f"{pose} -> {path}")
        if missing:
            joined = "\n".join(missing)
            raise FileNotFoundError(
                "The following pose images could not be located:\n" + joined
            )

    def __iter__(self) -> Iterable[Path]:
        return iter(self.images.values())

    def items(self):
        return self.images.items()


@dataclass
class PipelineConfig:
    """User configurable options for the reconstruction pipeline."""

    output_dir: Path
    project_name: str = "pose_to_model_session"
    generate_diagnostics: bool = True
    reconstruction_mode: str = "synthetic"
    metadata: Dict[str, str] = field(default_factory=dict)

    def prepare(self) -> None:
        """Create required directories for pipeline output."""
        self.output_dir = self.output_dir.expanduser().resolve()
        if not self.output_dir.exists():
            self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "artifacts").mkdir(exist_ok=True)
        (self.output_dir / "logs").mkdir(exist_ok=True)
