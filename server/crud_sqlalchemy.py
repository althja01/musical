# server/crud_sqlalchemy.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .model import Base
import pathlib
import tomllib

# Load config.toml from project root
config_path = pathlib.Path(__file__).resolve().parent.parent / "config.toml"
with open(config_path, "rb") as f:
    config = tomllib.load(f)

DB_URI = config["database"]["URI"]

engine = create_engine(DB_URI, echo=False, future=True)
Session = sessionmaker(bind=engine, expire_on_commit=False)

def init_db():
    Base.metadata.create_all(engine)

def get_session():
    return Session()
