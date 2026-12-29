from sqlalchemy.orm import declarative_base, sessionmaker
from src.data_pilot_ai.backend.settings import setting
from sqlalchemy import create_engine

engine = create_engine(url=setting.DATABSE_URL)
Base = declarative_base()

local_session = sessionmaker(bind=engine)

def get_db():
    db = local_session()
    try:
        yield db
    finally:
        db.close()

