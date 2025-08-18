# Flocculation Analyzer (Web)

Mobile-friendly FastAPI web app to upload a video and get:
- ROI detection image
- Processed overlay video
- Settling graph

Secure with a simple password (cookie based).

## Quick start (Docker)

```bash
# In project root
docker build -t floc-analyzer .
docker run --rm -p 8000:8000 \
  -e APP_PASSWORD=yourpassword \
  -e SECRET_KEY=your-secret-string \
  -v $(pwd)/data:/app/data \
  floc-analyzer
```

Open http://localhost:8000, enter password, upload MP4 and process.

## Local run (Python)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export APP_PASSWORD=yourpassword
export SECRET_KEY=your-secret-string
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

## PyInstaller single-binary server

Build a portable binary that launches the same server locally:

```bash
pip install pyinstaller
pyinstaller --onefile --add-data "app/templates:app/templates" \
  --add-data "app/static:app/static" \
  --hidden-import "scipy.signal" \
  --hidden-import "matplotlib.backends.backend_agg" \
  server.py

# Run
./dist/server
```

Set env vars `APP_PASSWORD` and `SECRET_KEY` before running.

## Notes
- Uses OpenCV headless build. For machines without libGL, ensure `libgl1` is installed (Dockerfile handles it).
- Outputs are stored under `data/outputs/<job-id>` and are exposed at `/data/...` for browser download.
# Flocculation Analyzer (Web)

Mobile-friendly FastAPI web app to upload a video and get:
- ROI detection image
- Processed overlay video
- Settling graph

Secure with a simple password (cookie based).

## Quick start (Docker)

```bash
# In project root
docker build -t floc-analyzer .
docker run --rm -p 8000:8000 \
  -e APP_PASSWORD=yourpassword \
  -e SECRET_KEY=your-secret-string \
  -v $(pwd)/data:/app/data \
  floc-analyzer
```

Open http://localhost:8000, enter password, upload MP4 and process.

## Local run (Python)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export APP_PASSWORD=yourpassword
export SECRET_KEY=your-secret-string
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

## PyInstaller single-binary server

Build a portable binary that launches the same server locally:

```bash
pip install pyinstaller
pyinstaller --onefile --add-data "app/templates:app/templates" \
  --add-data "app/static:app/static" \
  --hidden-import "scipy.signal" \
  --hidden-import "matplotlib.backends.backend_agg" \
  server.py

# Run
./dist/server
```

Set env vars `APP_PASSWORD` and `SECRET_KEY` before running.

## Notes
- Uses OpenCV headless build. For machines without libGL, ensure `libgl1` is installed (Dockerfile handles it).
- Outputs are stored under `data/outputs/<job-id>` and are exposed at `/data/...` for browser download.
