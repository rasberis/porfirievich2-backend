from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from core.config import settings



engine = create_engine(
    settings.DATABASE_URL,
)

Base = declarative_base()  # all our models will inherit from it

SessionLocal = sessionmaker(
    autocommit=False,  # we don't want all stmts to be commited
    bind=engine,
    autoflush=False,
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



def create_tables():
    Base.metadata.create_all(bind=engine)