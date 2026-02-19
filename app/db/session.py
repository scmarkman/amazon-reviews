from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def make_session_factory(db_url: str):
    engine = create_engine(db_url, future=True)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
