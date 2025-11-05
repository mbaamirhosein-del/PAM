# Pose-to-Model Demo

This prototype demonstrates a Python pipeline that:

1. Prompts for the canonical five body poses (front, back, left profile, right profile, and front with arms extended).
2. Creates a synthetic 3D body mesh (as a placeholder for a full photogrammetry workflow).
3. Generates an interactive HTML viewer with hoverable hotspots for major muscles.

## Getting Started

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.main run
```

After answering the prompts with the paths to your images, an HTML file is produced in the chosen output directory. Open it in a modern browser to inspect the annotated model.

### Integrating Real Reconstruction

The `ReconstructionPipeline._reconstruct_mesh` method is the insertion point for a true reconstruction backend (e.g., COLMAP + OpenMVS). Replace `_generate_synthetic_body` with calls into your photogrammetry stack and provide a `BodyMesh` constructed from the resulting mesh. The rest of the viewer code remains unchanged.
