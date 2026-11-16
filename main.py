from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from music.routes import router as music_route
from chat.routes import router as chat_route
from recommendation.routes import router as recommendation_route
from audio.routes import router as audio_route
from lyrics.routes import router as lyrics_route

app = FastAPI(title="Melody Music Recognition API")

# The mobile client talks to this API through a tunnel, so allow any origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def health():
    return {"status": "ok", "service": "melody-music-recognition-api"}


# Routes
app.include_router(music_route, prefix="/music")
app.include_router(chat_route, prefix="/chat")
app.include_router(recommendation_route, prefix="/recm")
app.include_router(audio_route, prefix="/audio")
app.include_router(lyrics_route, prefix="/lyrics")
