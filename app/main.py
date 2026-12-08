from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health
from app.db import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="myDoc", lifespan=lifespan)
app.include_router(health.router)
