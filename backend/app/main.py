from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import config, db
from .albums import router as albums_router
from .photos import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    db.migrate_storage_layout()
    yield


app = FastAPI(title="手机相册管理系统", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
app.include_router(albums_router, prefix="/api")

app.mount("/media/origin", StaticFiles(directory=str(config.PHOTOS_DIR)), name="origin")
app.mount("/media/thumb", StaticFiles(directory=str(config.THUMBS_DIR)), name="thumb")
app.mount("/media/bgm", StaticFiles(directory=str(config.BGM_DIR)), name="bgm")

dist_dir = config.BASE_DIR / "frontend" / "dist"
if dist_dir.exists():
    app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="frontend")