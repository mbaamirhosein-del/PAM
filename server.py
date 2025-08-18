import os
import sys
import uuid
from typing import Optional

from fastapi import FastAPI, Request, UploadFile, File, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from itsdangerous import TimestampSigner, BadSignature

from app.processing import run_analysis_on_video


APP_PASSWORD = os.getenv('APP_PASSWORD', 'changeme')
SECRET_KEY = os.getenv('SECRET_KEY', 'replace-this-secret')

app = FastAPI(title='Flocculation Analyzer')


def resource_path(*parts: str) -> str:
    base = getattr(sys, '_MEIPASS', os.path.abspath('.'))
    return os.path.join(base, *parts)


app.mount('/static', StaticFiles(directory=resource_path('app', 'static')), name='static')
app.mount('/data', StaticFiles(directory=os.path.abspath('data')), name='data')

templates = Jinja2Templates(directory=resource_path('app', 'templates'))


def get_signer() -> TimestampSigner:
    return TimestampSigner(SECRET_KEY)


def is_authenticated(request: Request) -> bool:
    cookie = request.cookies.get('session')
    if not cookie:
        return False
    try:
        value = get_signer().unsign(cookie, max_age=60 * 60 * 24 * 30).decode('utf-8')
        return value == 'ok'
    except BadSignature:
        return False


@app.get('/', response_class=HTMLResponse)
async def index(request: Request):
    if not is_authenticated(request):
        return templates.TemplateResponse('login.html', { 'request': request, 'error': None })
    return templates.TemplateResponse('index.html', { 'request': request })


@app.post('/login')
async def login(request: Request, password: str = Form(...)):
    if password != APP_PASSWORD:
        return templates.TemplateResponse('login.html', { 'request': request, 'error': 'Invalid password' })
    response = RedirectResponse(url='/', status_code=303)
    token = get_signer().sign(b'ok').decode('utf-8')
    response.set_cookie('session', token, httponly=True, samesite='lax', max_age=60 * 60 * 24 * 30)
    return response


@app.post('/upload', response_class=HTMLResponse)
async def upload(
    request: Request,
    file: UploadFile = File(...),
    left_label: str = Form('Left Cylinder'),
    right_label: str = Form('Right Cylinder'),
    start_time: float = Form(1.0),
):
    if not is_authenticated(request):
        return RedirectResponse(url='/', status_code=303)

    job_id = str(uuid.uuid4())
    base_dir = os.path.abspath('data')
    upload_dir = os.path.join(base_dir, 'uploads', job_id)
    output_dir = os.path.join(base_dir, 'outputs', job_id)
    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    input_path = os.path.join(upload_dir, file.filename or 'input.mp4')
    with open(input_path, 'wb') as f:
        f.write(await file.read())

    try:
        results = run_analysis_on_video(
            video_path=input_path,
            start_time=float(start_time),
            left_label=left_label,
            right_label=right_label,
            output_dir=output_dir,
        )
    except Exception as exc:
        return templates.TemplateResponse(
            'index.html',
            {
                'request': request,
                'error': f'Processing failed: {exc}',
            },
        )

    return RedirectResponse(url=f'/results/{job_id}', status_code=303)


@app.get('/results/{job_id}', response_class=HTMLResponse)
async def results(request: Request, job_id: str):
    if not is_authenticated(request):
        return RedirectResponse(url='/', status_code=303)
    output_dir = os.path.abspath(os.path.join('data', 'outputs', job_id))
    if not os.path.isdir(output_dir):
        return templates.TemplateResponse('index.html', { 'request': request, 'error': 'Invalid job id' })
    # Find files
    graph = None
    roi = None
    video = None
    for name in os.listdir(output_dir):
        if name.endswith('_graph.png'):
            graph = f'/data/outputs/{job_id}/{name}'
        elif name.endswith('_roi_detection.png'):
            roi = f'/data/outputs/{job_id}/{name}'
        elif name.endswith('_analysis_video.mp4'):
            video = f'/data/outputs/{job_id}/{name}'
    return templates.TemplateResponse(
        'results.html',
        {
            'request': request,
            'graph_url': graph,
            'roi_url': roi,
            'video_url': video,
            'job_id': job_id,
        },
    )

