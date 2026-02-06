# aiportal/db.py
from dotenv import load_dotenv
load_dotenv()   

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

PG_DSN = os.getenv("PG_DSN", "postgresql+psycopg://aiportal_app:CHANGE@127.0.0.1:5432/aiportal")

engine = create_engine(PG_DSN, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass
