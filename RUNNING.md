# Running Melody (backend API + mobile app)

Melody has two parts:

- `music_recognition_api` — the Python (FastAPI) backend + SQLite database
- the `melody_app` Flutter mobile application (separate repo/folder)

## 1. Backend API

From the `music_recognition_api` folder:

```bash
# create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# install dependencies
pip install -r requirements.txt

# create the database and fill it with sample songs
python seed_db.py

# start the API (http://127.0.0.1:8000)
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Check it is up: open `http://127.0.0.1:8000/` — it returns `{"status":"ok",...}`.
Interactive docs are at `http://127.0.0.1:8000/docs`.

### Endpoints used by the app
| Method | Path | Purpose |
|---|---|---|
| POST | `/audio/identify/` | upload a recorded clip (`file`, `user_id`), get matching songs |
| POST | `/audio/view_history/` | `{user_id}` -> that user's discovery history |
| POST | `/lyrics/search` | `{search_text, user_id}` -> songs matching text |
| GET  | `/lyrics/get_lyrics?song_id=` | lyrics for a song |
| GET  | `/music/genres/`, `/music/artist/` | catalogue data |

### Indexing real songs
`seed_db.py` fills the catalogue with sample metadata and synthetic
fingerprints. To make a real audio file recognizable, index it:

```bash
python index_song.py path/to/song.wav "Song Title" "Artist Name" <playback_url> <cover_url>
```

This computes the acoustic fingerprint of the file and stores it, after which
`/audio/identify/` will recognize clips of that song.

### Note on audio fingerprinting
Real recognition uses `librosa`/`numpy` to fingerprint audio. On Windows with
Smart App Control / an Application Control policy, the first import of numpy's
native DLLs can be blocked while the OS checks the files' reputation; simply
re-running the command a second time usually succeeds. If the audio libraries
still cannot load, `/audio/identify/` logs a warning and falls back to returning
the catalogue so the app keeps working, instead of crashing.

## 2. Mobile app

Edit **one** value in `melody_app/lib/api/config.dart` so the app can reach the
backend:

- Android emulator: `http://10.0.2.2:8000/`
- iOS simulator: `http://127.0.0.1:8000/`
- Physical phone: `http://<your-computer-LAN-IP>:8000/`
- Public tunnel: your ngrok URL (`ngrok http 8000`)

Then:

```bash
cd melody_app
flutter pub get
flutter run
```

(Requires the Flutter SDK and a running Android/iOS emulator or device.)
