import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ai.inference import get_predictor
from app.ai.labels import DR_CLASSES
from app.api.routes import admin, auth, predictions, profile, radiologist
from app.core.config import get_settings
from app.services.storage import ensure_dirs

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("retinasense")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Load the model once at startup, so a wrong MODEL_WEIGHTS_PATH fails here
    # instead of on the first upload.
    predictor = get_predictor()
    log.info("AI backend ready: %s %s", predictor.model_name, predictor.model_version)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.app_name} API",
        version="0.1.0",
        description="Academic diabetic retinopathy decision-support prototype. "
        "Not a medical device.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError):
        # Readable field errors without echoing submitted values (e.g. passwords) back.
        details = [
            {"field": ".".join(str(p) for p in err["loc"][1:]), "message": err["msg"]}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={"detail": "Please check the highlighted fields.", "errors": details},
        )

    for module in (auth, profile, predictions, admin, radiologist):
        app.include_router(module.router)

    @app.get("/api/health", tags=["meta"])
    def health():
        return {"status": "ok", "ai_backend": settings.ai_backend}

    @app.get("/api/meta/upload", tags=["meta"])
    def upload_rules():
        return {
            "max_upload_mb": settings.max_upload_mb,
            "allowed_image_types": settings.allowed_image_type_list,
            "min_image_side_px": settings.min_image_side_px,
        }

    @app.get("/api/meta/classes", tags=["meta"])
    def classes():
        return [{"index": i, "label": label} for i, label in enumerate(DR_CLASSES)]

    ensure_dirs()
    return app


app = create_app()
