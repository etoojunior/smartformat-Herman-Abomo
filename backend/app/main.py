from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import os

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

from app.core.database import init_db
from app.api.auth_routes import router as auth_router
from app.api.profile_routes import router as profile_router
from app.api.document_routes import router as document_router
from app.api.notification_routes import router as notification_router
from app.api.admin_routes import router as admin_router
from app.api.history_routes import router as history_router

# Dossiers persistants
DATA_DIR = os.environ.get("DATA_DIR", "data")
UPLOADS_DIR = os.path.join(os.getcwd(),"uploads")
AVATARS_DIR = os.path.join(UPLOADS_DIR, "avatars")

os.makedirs(AVATARS_DIR, exist_ok=True)

app = FastAPI(
    title="SmartFormat API",
    description="API IA pour le formatage de documents académiques",
    version="1.0.0",
)

app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    init_db()


@app.get("/")
def root():
    return {"message": "SmartFormat API running ✅"}


# Routers du moteur documentaire stable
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

# Routers auth / profil / historique / notifications
app.include_router(auth_router, prefix="/api")
app.include_router(profile_router, prefix="/api")
app.include_router(document_router, prefix="/api")
app.include_router(notification_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(history_router, prefix="/api")