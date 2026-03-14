import os
from django.core.asgi import get_asgi_application
from django.conf import settings
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.middleware.cors import CORSMiddleware
from starlette.staticfiles import StaticFiles

# Set Django settings module
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myproject.settings")

# Get Django ASGI app
django_app = get_asgi_application()

# Import FastAPI app and router
from .fastapi_app import app as fastapi_app, router as fastapi_router

# Include router (no extra prefix here; /api is handled by Mount)
fastapi_app.include_router(fastapi_router)

# Optional: CORS for FastAPI
fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Combine Django + FastAPI
application = Starlette(
    routes=[
        Mount("/api", fastapi_app),  # FastAPI handles /api
        Mount(settings.MEDIA_URL.rstrip('/'), app=StaticFiles(directory=settings.MEDIA_ROOT, check_dir=False), name='media'),
        Mount("/", django_app),      # Django handles everything else
    ]
)