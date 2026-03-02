from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from database import connect_db, close_db
from routes import patients, risk, alerts, hospitals, analytics, home, ambulances
from routes.auth import router as auth_router
from routes.websocket import router as ws_router
from routes.chatbot import router as chatbot_router
from routes.config import router as config_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(title="IERSS API v3", version="3.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chatbot_router)
app.include_router(config_router)
app.include_router(patients.router)
app.include_router(risk.router)
app.include_router(alerts.router)
app.include_router(hospitals.router)
app.include_router(ambulances.router)
app.include_router(analytics.router)
app.include_router(home.router)
app.include_router(ws_router)


@app.get("/")
async def root():
    return {"message": "IERSS API v3 — Voice AI + Smart Dispatch"}


@app.get("/health")
async def health():
    return {"status": "ok"}
