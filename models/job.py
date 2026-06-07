from db.database import Base
from sqlalchemy import Column, Integer, String, DateTime, func



class StoryJob(Base):
    __tablename__ = "story_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, index=True, unique=True)  # so this is basically an id that we show the frontend instead of showing the db id?
    session_id = Column(String, index=True) # why do we need session id if session id is stored in a story and in this table we have story_id?
    theme = Column(String) # why do we need theme? what does it mean?
    status = Column(String)
    error = Column(String, nullable=True)
    story_id = Column(Integer, nullable=True)  # why can it be nullable?
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)