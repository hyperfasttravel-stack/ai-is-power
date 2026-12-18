# init.py — устарел, схема БД находится в database.py
from app.database import init_db, DB_PATH
__all__ = ["init_db", "DB_PATH"]