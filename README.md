## Flocculation Analyzer (Web)

Run a small FastAPI server that accepts a video upload, runs your Python analysis, and returns the annotated video, ROI snapshot, and graph. Optimized for mobile Safari/Chrome so it works on iOS and Android as a simple website.

### Quickstart

1. Install dependencies:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r server/requirements.txt
```

2. Set a password (optional; default is `demo123`):

```bash
export APP_PASSWORD="your-strong-password"
```

3. Start the server:

```bash
uvicorn server.main:app --host 0.0.0.0 --port 8000
```

4. Open the app at `http://localhost:8000`. Enter the password, upload a video, and wait for results.

### Notes

- Outputs are saved under `server/output/<job_id>/` and accessible via the browser for download.
- For best ROI detection, keep both cylinders visible and steady for the first 5 seconds.
- The output video is an MP4 written via OpenCV. Some iOS browsers may require a download if the codec cannot play inline.

