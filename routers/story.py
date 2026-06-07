import uuid
import datetime as dt
import traceback as tb
from fastapi import (
    APIRouter, 
    BackgroundTasks,
    Response,
    Depends,
    Cookie,
    HTTPException
)
from schemas.job import (
    StoryJobResponse,

)
from schemas.story import (
    CreateStoryRequest,
    CompleteStoryResponse,
    CompleteStoryNodeResponse
)

from db.database import get_db, SessionLocal
from sqlalchemy.orm import Session
from models.job import StoryJob
from models.story import Story, StoryNode

from core.story_generator import StoryGenerator




router = APIRouter(
    prefix="/stories",  # we don't have to define the router
    tags=["stories"]  # only for the docs
)



def get_session_id(session_id: str | None = Cookie(None)):
    # argument name is the name of the cookie, to tell fastapi to get is from cookies we use Cookie()
    if not session_id:
        session_id = str(uuid.uuid4())
    return session_id




@router.post(
    "/create",
    response_model=StoryJobResponse,  # what is reponse model in fastapi
)
def create_story(
    request: CreateStoryRequest,  # is "request" is payload or just request?
    background_tasks: BackgroundTasks,
    response: Response,  # why do we get response in the request router? what does it store?
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db)
):
    response.set_cookie(
        key="session_id", 
        value=session_id,
        httponly=True  # when do you want to use False?
    )

    # it's important to note that uuid4() returns an object UUID which cannot be used for saving a model in sqlalchemy so we have to convert it to str
    job_id = str(uuid.uuid4())  

    job = StoryJob(
        job_id=job_id,
        session_id=session_id,
        theme=request.theme,
        status="pending"  # this status can be omitted if it's a default in the model. and also it's better to have a fixed set of available statuses
    )
    # adding to the session (transaction) and then committing? is the transaction analogy correct?
    db.add(job)
    db.commit()

    background_tasks.add_task(
        generate_story_task,  # why not use partial?
        job_id=job_id,
        theme=request.theme,
        session_id=session_id
    )

    # how is the sqlalchemy model converted to the StoryJobResponse?
    return job


def generate_story_task(
        job_id: int,
        theme: str,
        session_id: str
):
    # we need to define a new instance of db to make it separate from the creating a job in db
    # create the job (fast) != execute the job (long)

    # but why we can't use get_db()? Is it because it's a function for the fastapi parameter specifically?
    db = SessionLocal()

    try:
        # why do we get the job here and not just pass the job to this function? 
        # It makes it simpler because we definetely have the job. 
        # And the logic that checks if the job exists in db will be out of the generation function which is better logic separation, no?
        job = db.query(StoryJob).filter(StoryJob.job_id == job_id).first()

        if not job:
            return
        
        # are the nested try blocks a good practice in python?
        story = None
        try:
            job.status = "processing"
            db.commit()  # can you commit several times per db session?

            story = StoryGenerator.generate_story(
                db,
                session_id,
                theme
            )

            job.status = "completed"
        except Exception as e:
            job.status = "failed"
            job.error = tb.format_exc()
        finally:
            job.story_id = story.id if story else None
            job.completed_at = dt.datetime.now()
            db.commit()

    
    finally:
        db.close()




@router.get("/{story_id}/complete", response_model=CompleteStoryResponse)
def get_complete_story(
    story_id: int,  # everything that is in the url parameters should be in the endpoing arguments?
    db: Session = Depends(get_db)
):
    story = db.query(Story).filter(Story.id == story_id).first()

    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    
    # response for the frontend
    complete_story = build_complete_story_tree(db, story)
    return complete_story



def build_complete_story_tree(db: Session, story: Story) -> CompleteStoryResponse:
    nodes = db.query(StoryNode).filter(StoryNode.story_id == story.id).all()

    node_dict = {}
    for node in nodes:
        node_response = CompleteStoryNodeResponse(
            id=node.id,
            content=node.content,
            is_ending=node.is_ending,
            is_winning_ending=node.is_winning_ending,
            options=node.options
        )
        node_dict[node.id] = node_response

    root_node = next((node for node in nodes if node.is_root), None)
    if not root_node:
        raise HTTPException(status_code=500, detail="Story root node not found")

    return CompleteStoryResponse(
        id=story.id,
        title= story.title,
        session_id=story.session_id,
        created_at=story.created_at,
        root_node=node_dict[root_node.id],
        all_nodes=node_dict
    )