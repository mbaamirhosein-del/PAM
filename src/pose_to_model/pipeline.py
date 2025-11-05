"""Core orchestration for the photogrammetry-to-viewer pipeline."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, List

import numpy as np

from .config import PipelineConfig, PoseImages
from .viewer import BodyMesh, MuscleHotspot, ViewerBuilder

logger = logging.getLogger(__name__)


@dataclass
class ReconstructionArtifact:
    """Structured result of the reconstruction stage."""

    mesh: BodyMesh
    hotspots: List[MuscleHotspot]
    metadata_path: Path


class ReconstructionPipeline:
    """High-level pipeline that ties input, reconstruction, and visualization together."""

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.config.prepare()
        self._setup_logging()

    def _setup_logging(self) -> None:
        log_path = self.config.output_dir / "logs" / "pipeline.log"
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            handlers=[logging.FileHandler(log_path), logging.StreamHandler()],
        )
        logger.info("Pipeline logging initialized -> %s", log_path)

    def run(self, images: PoseImages) -> Path:
        """Execute the pipeline and return the path to the interactive viewer."""
        logger.info("Validating input images")
        images.validate()
        self._serialize_manifest(images)
        artifact = self._reconstruct_mesh(images)
        output_path = self._render_viewer(artifact)
        logger.info("Viewer generated at %s", output_path)
        return output_path

    # ------------------------------------------------------------------
    # Pipeline stages
    # ------------------------------------------------------------------
    def _serialize_manifest(self, images: PoseImages) -> None:
        manifest = {
            "project_name": self.config.project_name,
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "images": {pose: str(path) for pose, path in images.items()},
            "metadata": self.config.metadata,
        }
        manifest_path = self.config.output_dir / "artifacts" / "input_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2))
        logger.info("Serialized manifest -> %s", manifest_path)

    def _reconstruct_mesh(self, images: PoseImages) -> ReconstructionArtifact:
        """Create a placeholder mesh and hotspots from the supplied images."""
        logger.info(
            "Starting %s reconstruction for %d images",
            self.config.reconstruction_mode,
            len(list(images)),
        )
        # In lieu of running a heavy photogrammetry pipeline, generate a synthetic mesh
        # that approximates the human form. This keeps the demo self-contained while
        # providing a drop-in location for integrating COLMAP/OpenMVS/etc.
        mesh = self._generate_synthetic_body()
        hotspots = ViewerBuilder.default_hotspots()
        metadata_path = self._store_reconstruction_metadata(mesh, hotspots)
        return ReconstructionArtifact(mesh=mesh, hotspots=hotspots, metadata_path=metadata_path)

    def _generate_synthetic_body(self) -> BodyMesh:
        logger.info("Generating analytic body mesh")
        # Generate a simple cylindrical torso with a spherical head and appendages.
        # The mesh uses normalized units to keep the viewer lightweight.
        height_segments = 32
        radial_segments = 36
        theta = np.linspace(0, 2 * np.pi, radial_segments, endpoint=False)
        z = np.linspace(-1.0, 1.0, height_segments)
        vertices = []
        for zi in z:
            radius_scale = 0.4 + 0.1 * np.cos(zi * np.pi)
            for angle in theta:
                x = radius_scale * np.cos(angle)
                y = radius_scale * np.sin(angle)
                vertices.append((x, y, zi))
        vertices = np.array(vertices)

        faces: List[List[int]] = []
        for i in range(height_segments - 1):
            for j in range(radial_segments):
                current = i * radial_segments + j
                next_j = i * radial_segments + (j + 1) % radial_segments
                upper = (i + 1) * radial_segments + j
                upper_next = (i + 1) * radial_segments + (j + 1) % radial_segments
                faces.append([current, next_j, upper])
                faces.append([next_j, upper_next, upper])

        # Append a simplified head represented as a scaled sphere.
        head_center = np.array([0.0, 0.0, 1.25])
        head_radius = 0.35
        head_theta = np.linspace(0, 2 * np.pi, radial_segments, endpoint=False)
        head_phi = np.linspace(0, np.pi, radial_segments // 2)
        head_vertices_offset = len(vertices)
        for phi in head_phi:
            for angle in head_theta:
                x = head_center[0] + head_radius * np.sin(phi) * np.cos(angle)
                y = head_center[1] + head_radius * np.sin(phi) * np.sin(angle)
                zc = head_center[2] + head_radius * np.cos(phi)
                vertices = np.vstack([vertices, (x, y, zc)])
        head_rows = len(head_phi)
        for i in range(head_rows - 1):
            for j in range(radial_segments):
                idx = head_vertices_offset + i * radial_segments + j
                idx_next = head_vertices_offset + i * radial_segments + (j + 1) % radial_segments
                idx_up = head_vertices_offset + (i + 1) * radial_segments + j
                idx_up_next = head_vertices_offset + (i + 1) * radial_segments + (j + 1) % radial_segments
                faces.append([idx, idx_next, idx_up])
                faces.append([idx_next, idx_up_next, idx_up])

        mesh = BodyMesh(vertices=vertices, faces=np.array(faces, dtype=int))
        logger.info(
            "Synthetic body mesh created -> %d vertices, %d faces",
            len(mesh.vertices),
            len(mesh.faces),
        )
        return mesh

    def _store_reconstruction_metadata(
        self, mesh: BodyMesh, hotspots: Iterable[MuscleHotspot]
    ) -> Path:
        metadata = {
            "vertex_count": int(len(mesh.vertices)),
            "face_count": int(len(mesh.faces)),
            "hotspots": [hotspot.to_dict() for hotspot in hotspots],
        }
        metadata_path = self.config.output_dir / "artifacts" / "reconstruction.json"
        metadata_path.write_text(json.dumps(metadata, indent=2))
        logger.info("Stored reconstruction metadata -> %s", metadata_path)
        return metadata_path

    def _render_viewer(self, artifact: ReconstructionArtifact) -> Path:
        output_path = self.config.output_dir / f"{self.config.project_name}.html"
        builder = ViewerBuilder(mesh=artifact.mesh, hotspots=artifact.hotspots)
        builder.write_html(output_path)
        return output_path
