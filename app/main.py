from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database.connection import init_db
from app.routes import shipments, conversations, messages
from app.routes import chat


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Dellivery NDR Rescue API",
    description="Backend API for managing shipments, conversations and messages",
    version="1.0.0",
    lifespan=lifespan
)


app.include_router(shipments.router)
app.include_router(conversations.router)
app.include_router(messages.router)
app.include_router(chat.router)


@app.get("/")
def root():
    return {
        "message": "Dellivery NDR Rescue API is running successfully"
    }