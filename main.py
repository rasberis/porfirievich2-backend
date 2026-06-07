from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from core.config import settings
from routers import job, story
from db.database import create_tables
import logging

logging.basicConfig(filename="app.log", level=logging.DEBUG)

# why do you put this code here? what is the better place?
# and how is it handled, if the tables already exist?
create_tables()


app = FastAPI(
    title="Прокофьевич 2",
    description="code with tim tutorial",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# what is add_api_route? I accidentely used it instead of include_router
app.include_router(job.router, prefix=settings.API_PREFIX)
app.include_router(story.router, prefix=settings.API_PREFIX)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )