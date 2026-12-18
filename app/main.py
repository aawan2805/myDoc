from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import documents, health, ask
from app.api.errors import register_error_handlers
from app.db import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="myDoc", lifespan=lifespan)
register_error_handlers(app)
app.include_router(health.router)
app.include_router(documents.router)
app.include_router(ask.router)
