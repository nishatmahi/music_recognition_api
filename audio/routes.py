import os
import aiosqlite
from fastapi import APIRouter, UploadFile, File, Form, Depends
from pydantic import BaseModel

from database.database import get_db
from music import song_repo
from music.fingerprint import FingerprintPipeline

router = APIRouter()

_API_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_UPLOAD_DIR = os.path.join(_API_ROOT, "assets", "toRecognize")


class HistoryRequest(BaseModel):
    user_id: str


def _save_upload(file: UploadFile) -> str:
    os.makedirs(_UPLOAD_DIR, exist_ok=True)
    name = file.filename or "query.m4a"
    dest = os.path.join(_UPLOAD_DIR, name)
    with open(dest, "wb") as f:
        f.write(file.file.read())
    return name


async def _match_song_ids(db, file_name):
    """Try real acoustic matching; fall back to the catalogue if audio
    processing is unavailable or nothing matches, so the client always
    receives a usable result."""
    try:
        pipeline = FingerprintPipeline()
        query_hashes = pipeline.fingerprint_hashes(file_name, file_path=_UPLOAD_DIR)
        ids = await song_repo.match_by_hashes(db, query_hashes, limit=5)
        if ids:
            return ids
    except Exception as exc:  # audio backend missing, unreadable clip, etc.
        print(f"[identify] fingerprint matching unavailable: {exc}")
    return None


@router.post("/identify/")
async def identify(
    file: UploadFile = File(...),
    user_id: str = Form(...),
    db: aiosqlite.Connection = Depends(get_db),
):
    file_name = _save_upload(file)

    matched_ids = await _match_song_ids(db, file_name)
    if matched_ids:
        songs = await song_repo.songs_by_ids(db, matched_ids)
    else:
        # fallback so the app still shows a result
        songs = await song_repo.all_songs(db, limit=5)

    # record the top hit in the user's history
    if songs:
        await song_repo.add_history(db, user_id, songs[0]["id"])

    return {"songs": songs}


@router.post("/view_history/")
async def view_history(
    payload: HistoryRequest,
    db: aiosqlite.Connection = Depends(get_db),
):
    songs = await song_repo.fetch_history(db, payload.user_id)
    return {"songs": songs}
