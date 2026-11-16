"""Index a real audio file into the database as a recognizable song.

Computes the acoustic fingerprint of the given audio file and stores the song
metadata plus its fingerprints, so /audio/identify can recognize clips of it.

    python index_song.py <audio_file> "Song Title" "Artist Name" [playback_url] [cover_url]

Requires the audio libraries (librosa/numpy) to be importable.
"""
import os
import sys
import sqlite3

API_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(API_ROOT, "system.db")

sys.path.insert(0, API_ROOT)
from music.fingerprint import FingerprintPipeline  # noqa: E402


def index_song(audio_path, title, artist_name, playback_url="", cover_url=""):
    folder = os.path.dirname(os.path.abspath(audio_path))
    name = os.path.basename(audio_path)

    pipe = FingerprintPipeline()
    hashes = pipe.fingerprint_hashes(name, file_path=folder)
    if not hashes:
        raise SystemExit("No fingerprints produced; is the audio file valid?")

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    cur.execute("INSERT INTO artist (artist_name) VALUES (?)", (artist_name,))
    artist_id = cur.lastrowid
    cur.execute(
        "INSERT INTO music (music_name, cover_img, playback_url) VALUES (?, ?, ?)",
        (title, cover_url, playback_url),
    )
    music_id = cur.lastrowid
    cur.execute(
        "INSERT INTO music_artist (music_id, artist_id) VALUES (?, ?)",
        (music_id, artist_id),
    )
    cur.executemany(
        "INSERT INTO music_fingerprint (music_id, music_hash, music_hash_with_previous_sec, curr_sec) VALUES (?, ?, ?, ?)",
        [(music_id, h, h, sec) for (sec, h) in hashes],
    )
    con.commit()
    con.close()
    print(f"Indexed '{title}' by {artist_name} as music_id={music_id} with {len(hashes)} fingerprints.")
    return music_id


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(__doc__)
        raise SystemExit(1)
    audio = sys.argv[1]
    title = sys.argv[2]
    artist = sys.argv[3]
    playback = sys.argv[4] if len(sys.argv) > 4 else ""
    cover = sys.argv[5] if len(sys.argv) > 5 else ""
    index_song(audio, title, artist, playback, cover)
