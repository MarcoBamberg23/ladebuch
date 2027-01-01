from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .db import init_db
from .models import fehler_text
from .routers import dashboard, daten, einstellungen, ladevorgaenge, monats_km, server

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / 'static'


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title='Ladebuch', lifespan=lifespan)


@app.middleware('http')
async def keine_ausgabe_zwischenspeichern(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == '/' or request.url.path.startswith('/static'):
        response.headers['Cache-Control'] = 'no-cache'
    return response


@app.exception_handler(RequestValidationError)
async def validierungsfehler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={'detail': fehler_text(exc)})


app.include_router(ladevorgaenge.router)
app.include_router(monats_km.router)
app.include_router(einstellungen.router)
app.include_router(dashboard.router)
app.include_router(daten.router)
app.include_router(server.router)

app.mount('/static', StaticFiles(directory=STATIC), name='static')


@app.get('/', include_in_schema=False)
def index():
    return FileResponse(STATIC / 'index.html')
