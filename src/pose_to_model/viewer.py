"""Generate an interactive 3D viewer with annotated muscles."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

import numpy as np
import plotly.graph_objects as go


@dataclass
class BodyMesh:
    vertices: np.ndarray
    faces: np.ndarray


@dataclass
class MuscleHotspot:
    name: str
    description: str
    position: np.ndarray
    side: str | None = None

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "position": self.position.tolist(),
            "side": self.side,
        }


class ViewerBuilder:
    """Create Plotly-based HTML viewers for the reconstructed body mesh."""

    def __init__(self, mesh: BodyMesh, hotspots: Iterable[MuscleHotspot]):
        self.mesh = mesh
        self.hotspots = list(hotspots)

    @staticmethod
    def default_hotspots() -> List[MuscleHotspot]:
        return [
            MuscleHotspot(
                name="Pectoralis Major",
                description="Primary chest muscle aiding in shoulder flexion.",
                position=np.array([0.0, 0.25, 0.2]),
            ),
            MuscleHotspot(
                name="Deltoid",
                description="Shoulder muscle responsible for arm abduction.",
                position=np.array([0.35, 0.2, 0.4]),
                side="right",
            ),
            MuscleHotspot(
                name="Deltoid",
                description="Shoulder muscle responsible for arm abduction.",
                position=np.array([-0.35, 0.2, 0.4]),
                side="left",
            ),
            MuscleHotspot(
                name="Biceps Brachii",
                description="Flexes the elbow and supinates the forearm.",
                position=np.array([0.4, 0.0, 0.15]),
                side="right",
            ),
            MuscleHotspot(
                name="Biceps Brachii",
                description="Flexes the elbow and supinates the forearm.",
                position=np.array([-0.4, 0.0, 0.15]),
                side="left",
            ),
            MuscleHotspot(
                name="Rectus Abdominis",
                description="Stabilizes the core and flexes the lumbar spine.",
                position=np.array([0.0, 0.0, -0.1]),
            ),
            MuscleHotspot(
                name="Quadriceps",
                description="Extends the knee and flexes the hip.",
                position=np.array([0.2, 0.1, -0.75]),
                side="right",
            ),
            MuscleHotspot(
                name="Quadriceps",
                description="Extends the knee and flexes the hip.",
                position=np.array([-0.2, 0.1, -0.75]),
                side="left",
            ),
            MuscleHotspot(
                name="Gastrocnemius",
                description="Primary calf muscle aiding in plantar flexion.",
                position=np.array([0.15, 0.05, -1.2]),
                side="right",
            ),
            MuscleHotspot(
                name="Gastrocnemius",
                description="Primary calf muscle aiding in plantar flexion.",
                position=np.array([-0.15, 0.05, -1.2]),
                side="left",
            ),
            MuscleHotspot(
                name="Latissimus Dorsi",
                description="Extends, adducts, and medially rotates the arm.",
                position=np.array([0.0, -0.3, 0.0]),
            ),
            MuscleHotspot(
                name="Gluteus Maximus",
                description="Major hip extensor located in the buttocks.",
                position=np.array([0.0, -0.2, -0.85]),
            ),
        ]

    def build_figure(self) -> go.Figure:
        mesh = self.mesh
        mesh_trace = go.Mesh3d(
            x=mesh.vertices[:, 0],
            y=mesh.vertices[:, 1],
            z=mesh.vertices[:, 2],
            i=self.mesh.faces[:, 0],
            j=self.mesh.faces[:, 1],
            k=self.mesh.faces[:, 2],
            color="#b49778",
            opacity=0.85,
            lighting=dict(ambient=0.5, specular=0.6),
            name="Reconstructed Body",
        )

        hotspot_trace = go.Scatter3d(
            x=[hot.position[0] for hot in self.hotspots],
            y=[hot.position[1] for hot in self.hotspots],
            z=[hot.position[2] for hot in self.hotspots],
            mode="markers",
            marker=dict(size=6, color="#ff4f4f"),
            hovertext=[self._format_hover_text(hot) for hot in self.hotspots],
            hoverinfo="text",
            name="Muscle Hotspots",
        )

        fig = go.Figure(data=[mesh_trace, hotspot_trace])
        fig.update_layout(
            title="Interactive Anatomical Model",
            scene=dict(
                xaxis=dict(visible=False),
                yaxis=dict(visible=False),
                zaxis=dict(visible=False),
                aspectmode="data",
                dragmode="orbit",
            ),
            legend=dict(orientation="h"),
        )
        return fig

    def write_html(self, output_path: Path) -> None:
        figure = self.build_figure()
        figure.write_html(str(output_path), include_plotlyjs="cdn", full_html=True)

    def _format_hover_text(self, hotspot: MuscleHotspot) -> str:
        base = f"<b>{hotspot.name}</b>"
        if hotspot.side:
            base += f" ({hotspot.side})"
        base += f"<br/>{hotspot.description}"
        return base
