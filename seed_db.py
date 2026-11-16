"""Rebuild system.db from the schema and fill it with sample data so the API
has something to serve. Uses only sqlite3 (no audio libraries), so it runs
anywhere. Real deployments would replace the synthetic fingerprints below with
fingerprints computed from actual audio via the indexing pipeline.

    python seed_db.py
"""
import os
import random
import sqlite3

API_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(API_ROOT, "system.db")
SCHEMA_PATH = os.path.join(API_ROOT, "database", "create_database.sql")

GENRES = [
    "Pop", "Rock", "Jazz", "Classical", "Hip Hop", "Electronic", "Folk",
    "Blues", "Country", "Reggae", "Metal", "Soul", "Funk", "Indie",
    "R&B", "Acoustic",
]

ARTISTS = ["Aurora Lane", "The Night Owls", "Maya Rhodes", "Blue Harbor", "Echo Valley"]

# Generic placeholder lyrics (not from any real song, to avoid copyright).
PLACEHOLDER_LYRICS = (
    "This is a sample lyric line for demonstration.\n"
    "The melody carries on through the night.\n"
    "Every beat a step along the way.\n"
    "Humming softly till the morning light."
)

SONGS = [
    # (title, artist_index, genre_index)
    ("City Lights", 0, 0),
    ("Midnight Drive", 1, 1),
    ("Golden Hour", 2, 15),
    ("Ocean Breeze", 3, 5),
    ("Paper Planes", 4, 13),
]

SAMPLE_AUDIO = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-{n}.mp3"
SAMPLE_COVER = "https://picsum.photos/seed/melody{n}/300/300"


def reset_schema(cur):
    # drop every existing user table, then recreate from the schema file
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    for (name,) in cur.fetchall():
        cur.execute(f'DROP TABLE IF EXISTS "{name}"')
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        cur.executescript(f.read())


def synthetic_hashes(music_id, count=40):
    """Deterministic per-song integer hashes standing in for real fingerprints."""
    rng = random.Random(music_id * 7919)
    return [(sec, rng.getrandbits(48)) for sec in range(count)]


def main():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    reset_schema(cur)

    for g in GENRES:
        cur.execute("INSERT INTO genre (genre_name) VALUES (?)", (g,))
    for a in ARTISTS:
        cur.execute("INSERT INTO artist (artist_name) VALUES (?)", (a,))

    for idx, (title, artist_i, genre_i) in enumerate(SONGS, start=1):
        cur.execute(
            "INSERT INTO music (music_name, cover_img, playback_url, lyrics) VALUES (?, ?, ?, ?)",
            (title, SAMPLE_COVER.format(n=idx), SAMPLE_AUDIO.format(n=idx), PLACEHOLDER_LYRICS),
        )
        music_id = cur.lastrowid
        cur.execute(
            "INSERT INTO music_artist (music_id, artist_id) VALUES (?, ?)",
            (music_id, artist_i + 1),
        )
        cur.execute(
            "INSERT INTO music_genre (music_id, genre_id) VALUES (?, ?)",
            (music_id, genre_i + 1),
        )
        for sec, h in synthetic_hashes(music_id):
            cur.execute(
                "INSERT INTO music_fingerprint (music_id, music_hash, music_hash_with_previous_sec, curr_sec) VALUES (?, ?, ?, ?)",
                (music_id, h, h, sec),
            )

    con.commit()

    counts = {}
    for t in ("genre", "artist", "music", "music_artist", "music_fingerprint", "history"):
        counts[t] = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    con.close()
    print("Seeded system.db:", counts)


if __name__ == "__main__":
    main()
