"""Command-line interface for collecting pose images and executing the pipeline."""
from __future__ import annotations

import typer
from pathlib import Path
from typing import Dict

from .config import POSE_NAMES, PipelineConfig, PoseImages
from .pipeline import ReconstructionPipeline

app = typer.Typer(add_completion=False, help="Pose-based photogrammetry pipeline")


def _prompt_for_pose_images() -> PoseImages:
    typer.echo("Provide absolute or relative paths for the required pose images:\n")
    collected: Dict[str, Path] = {}
    for pose in POSE_NAMES:
        prompt = pose.replace("_", " ").title()
        path_str = typer.prompt(f"Path for {prompt}")
        collected[pose] = Path(path_str)
    images = PoseImages.from_paths(collected)
    return images


def _prompt_for_output_dir() -> Path:
    default_dir = Path.cwd() / "pose_to_model_output"
    path_str = typer.prompt(
        "Output directory for artifacts", default=str(default_dir)
    )
    return Path(path_str)


@app.command()
def run(
    project_name: str = typer.Option(
        "pose_to_model_session", "--project-name", help="Identifier for this run"
    ),
    reconstruction_mode: str = typer.Option(
        "synthetic",
        "--mode",
        help="Reconstruction backend (synthetic, colmap, custom)",
    ),
):
    """Collect five pose images and generate an interactive 3D viewer."""
    typer.echo("\n=== Pose To Model Pipeline ===\n")
    images = _prompt_for_pose_images()
    output_dir = _prompt_for_output_dir()
    config = PipelineConfig(
        output_dir=output_dir,
        project_name=project_name,
        reconstruction_mode=reconstruction_mode,
        metadata={"mode": reconstruction_mode},
    )
    pipeline = ReconstructionPipeline(config=config)
    viewer_path = pipeline.run(images)
    typer.echo(f"\nViewer ready: {viewer_path}\n")
    typer.echo("Open the HTML file in a modern browser to explore the annotated model.")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
