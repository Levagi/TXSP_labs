import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv(Path(__file__).resolve().parent.parent / '.env')


def make_engine():
    password = os.getenv('DB_PASSWORD')
    if not password:
        raise RuntimeError('Укажите DB_PASSWORD в .env')
    return create_engine(URL.create(
        'postgresql+psycopg', username=os.getenv('DB_USER', 'library_app'),
        password=password, host=os.getenv('DB_HOST', 'localhost'),
        port=int(os.getenv('DB_PORT', '5432')),
        database=os.getenv('DB_NAME', 'library_db'),
    ), pool_pre_ping=True)


def make_session_factory(engine):
    return sessionmaker(engine, expire_on_commit=False)
