from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os

from .db import init_db
from .routers import auth, tickets

app = FastAPI(title="ValetLite+ API", version="0.1.0")

# PWA static mount
PWA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "pwa"))
app.mount("/pwa", StaticFiles(directory=PWA_DIR, html=True, check_dir=False), name="pwa")

# CORS (boleh sesuaikan, ini cukup longgar untuk LAN)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def _startup():
    init_db()

# Routers
app.include_router(auth.router)
app.include_router(tickets.router)
