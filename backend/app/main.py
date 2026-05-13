from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.format import router as format_router
from app.routes.upload import router as upload_router
from app.routes.split_sections import router as split_router
from app.routes.improve_sections import router as improve_router
from app.routes.rebuild import router as rebuild_router
from app.routes.restructure import router as restructure_router
from app.routes.forms import router as forms_router
from app.routes.cover import router as cover_router
from app.routes.generate import router as generate_router
from app.routes.process import router as process_router

app = FastAPI(
    title="SmartFormat API",
    description="API IA pour le formatage de documents académiques",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "SmartFormat API running ✅"}


# Routers
app.include_router(format_router, prefix="/api")
app.include_router(upload_router, prefix="/api")
app.include_router(split_router, prefix="/api")
app.include_router(improve_router, prefix="/api")
app.include_router(rebuild_router, prefix="/api")
app.include_router(restructure_router, prefix="/api")
app.include_router(forms_router, prefix="/api")
app.include_router(cover_router, prefix="/api")
app.include_router(generate_router, prefix="/api")
app.include_router(process_router, prefix="/api")