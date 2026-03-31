from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, close_db
from app.chroma import init_chroma, close_chroma
from app.routers import health, transactions, accounts, budgets, chat


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await init_chroma()
    yield
    await close_db()
    await close_chroma()


app = FastAPI(
    title="IE-Agent-Local",
    description="Agente financiero personal que vive en tu homelab",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(transactions.router)
app.include_router(accounts.router)
app.include_router(budgets.router)
app.include_router(chat.router)


@app.get("/")
async def root():
    return {
        "name": "IE-Agent-Local",
        "version": "0.1.0",
        "description": "Agente financiero personal",
    }
