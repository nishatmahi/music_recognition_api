import os
import aiosqlite
from types import SimpleNamespace

# Resolve the database path relative to the api root (parent of this folder)
# so the server works no matter which directory it is launched from.
_API_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DB_PATH = os.path.join(_API_ROOT, "system.db")

config = SimpleNamespace(path=_DB_PATH)


async def get_db():
    async with aiosqlite.connect(config.path) as db:
        db.row_factory = aiosqlite.Row
        yield db
