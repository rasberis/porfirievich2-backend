from fastapi import APIRouter, Depends, HTTPException
from schemas.job import StoryJobResponse

from db.database import get_db
from sqlalchemy.orm import Session
from models.job import StoryJob


router = APIRouter(
    prefix="/jobs",
    tags=["jobs"]
)



@router.get("/{job_id}", response_model=StoryJobResponse)
def get_job_status(
    job_id: str,
    db: Session = Depends(get_db)
):
    job = db.query(StoryJob).filter(StoryJob.job_id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return job