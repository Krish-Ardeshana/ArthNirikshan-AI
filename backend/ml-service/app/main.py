"""FastAPI application entrypoint for ArthNirikshan AI ML Service."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.core.config import settings
from app.services.model_service import model_service

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate()
    model_service.load()
    yield


app = FastAPI(
    title="ArthNirikshan AI — ML Inference Service",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)
