
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.connection import init_db
from app.routes import shipments, conversations, messages, events,ops
from app.routes import chat



@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Dellivery NDR Rescue API",
    description="Backend API for managing shipments, conversations, messages and shipment timeline",
    version="1.0.0",
    lifespan=lifespan
)


# Allow frontend development server to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(shipments.router)
app.include_router(conversations.router)
app.include_router(messages.router)
app.include_router(chat.router)
app.include_router(events.router)
app.include_router(ops.router)


@app.get("/")
def root():
    return {
        "message": "Dellivery NDR Rescue API is running successfully"
    }
