"""晋宜斋联络系统 — FastAPI Application Entry Point"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db, close_db
from app.routers.contact import router as contact_router
from app.routers.admin import router as admin_router
from app.config import HOST, PORT


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    print("🐮 晋宜斋联络系统启动中...")
    await init_db()
    print(f"🚀 服务监听 {HOST}:{PORT}")
    yield
    print("🐮 晋宜斋联络系统关闭中...")
    await close_db()


app = FastAPI(
    title="晋宜斋联络系统",
    description="Contact management backend for 晋宜斋",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(contact_router)
app.include_router(admin_router)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "jinyizhai-backend"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=PORT,
        reload=False,
        log_level="info",
    )
