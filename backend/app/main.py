from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import time
import logging

logger = logging.getLogger(__name__)

def create_tables():
    # Import here to avoid circular imports
    from app.db.mysql import engine, Base
    from app.models import user, chat, message, document

    # Retry loop — wait for MySQL to be truly ready
    for attempt in range(10):
        try:
            Base.metadata.create_all(bind=engine)
            logger.info("✅ Database tables created successfully")
            return
        except Exception as e:
            logger.warning(f"DB not ready yet (attempt {attempt + 1}/10): {e}")
            time.sleep(3)

    raise RuntimeError("Could not connect to MySQL after 10 attempts")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs on startup
    create_tables()
    yield
    # Runs on shutdown (nothing needed yet)

app = FastAPI(
    title="GRACE API",
    description="Grounded Reasoning And Conversation Engine",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "GRACE API is running"}

@app.get("/health")
def health():
    return {"status": "ok"}

from app.routers import auth, chat, document, stream

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(document.router)
app.include_router(stream.router)
