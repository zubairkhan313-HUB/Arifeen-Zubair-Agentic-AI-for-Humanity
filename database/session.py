import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

if os.getenv("VERCEL"):
    database_path = Path("/tmp") / "kaarigar.db"
else:
    database_path = Path(__file__).resolve().parent.parent / "kaarigar.db"

engine=create_engine(f"sqlite:///{database_path}",connect_args={"check_same_thread":False})
SessionLocal=sessionmaker(autocommit=False,autoflush=False,bind=engine)
Base=declarative_base()
def get_db():
    db=SessionLocal()
    try: yield db
    finally: db.close()
