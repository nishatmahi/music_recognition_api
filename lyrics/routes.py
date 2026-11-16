import aiosqlite
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from database.database import get_db
from music import song_repo

router = APIRouter()


class LyricsSearchRequest(BaseModel):
    search_text: str
    user_id: str | None = None


@router.post("/search")
async def search(
    payload: LyricsSearchRequest,
    db: aiosqlite.Connection = Depends(get_db),
):
    songs = await song_repo.search_songs(db, payload.search_text)
    return {"songs": songs}


@router.get("/get_lyrics")
async def get_lyrics(
    song_id: int = Query(...),
    db: aiosqlite.Connection = Depends(get_db),
):
    lyrics = await song_repo.get_lyrics(db, song_id)
    return {"song_id": song_id, "lyrics": lyrics}
