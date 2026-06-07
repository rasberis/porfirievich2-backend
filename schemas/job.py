from pydantic import BaseModel
import datetime as dt



class StoryJobBase(BaseModel):
    theme: str



# for the response to frontend we use a separate schema
class StoryJobResponse(BaseModel):
    job_id: str
    theme: str
    created_at: dt.datetime
    completed_at: dt.datetime | None = None
    story_id: int | None = None
    error: str | None = None

    class Config:
        from_attributes = True


class StoryJobCreate(StoryJobBase):
    pass
