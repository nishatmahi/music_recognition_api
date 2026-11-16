"""Shared database helpers for turning music rows into the JSON shape the
mobile app expects: {id, mname, artist_name, cover_image, playback_url}."""

import aiosqlite

# One song row, with the first linked artist name folded in.
_SONG_SELECT = """
    SELECT m.music_id        AS id,
           m.music_name      AS mname,
           COALESCE(a.artist_name, 'Unknown Artist') AS artist_name,
           COALESCE(m.cover_img, '')    AS cover_image,
           COALESCE(m.playback_url, '') AS playback_url
    FROM music m
    LEFT JOIN music_artist ma ON ma.music_id = m.music_id
    LEFT JOIN artist a        ON a.artist_id = ma.artist_id
"""


def _row_to_song(row):
    return {
        "id": row["id"],
        "mname": row["mname"],
        "artist_name": row["artist_name"],
        "cover_image": row["cover_image"],
        "playback_url": row["playback_url"],
    }


async def all_songs(db: aiosqlite.Connection, limit: int = 10):
    cur = await db.execute(_SONG_SELECT + " GROUP BY m.music_id ORDER BY m.music_id LIMIT ?", (limit,))
    rows = await cur.fetchall()
    await cur.close()
    return [_row_to_song(r) for r in rows]


async def songs_by_ids(db: aiosqlite.Connection, ids):
    if not ids:
        return []
    placeholders = ",".join("?" for _ in ids)
    cur = await db.execute(
        _SONG_SELECT + f" WHERE m.music_id IN ({placeholders}) GROUP BY m.music_id",
        tuple(ids),
    )
    rows = await cur.fetchall()
    await cur.close()
    by_id = {r["id"]: _row_to_song(r) for r in rows}
    # preserve the ranking order given by `ids`
    return [by_id[i] for i in ids if i in by_id]


async def search_songs(db: aiosqlite.Connection, text: str, limit: int = 10):
    like = f"%{(text or '').strip()}%"
    cur = await db.execute(
        _SONG_SELECT
        + " WHERE m.music_name LIKE ? OR m.lyrics LIKE ? OR a.artist_name LIKE ?"
        + " GROUP BY m.music_id ORDER BY m.music_id LIMIT ?",
        (like, like, like, limit),
    )
    rows = await cur.fetchall()
    await cur.close()
    return [_row_to_song(r) for r in rows]


async def match_by_hashes(db: aiosqlite.Connection, query_hashes, limit: int = 5):
    """Vote-count matching: for each query hash, every stored fingerprint with
    the same hash gives its song one vote. Songs are ranked by total votes."""
    hash_values = [h for (_sec, h) in query_hashes]
    if not hash_values:
        return []
    placeholders = ",".join("?" for _ in hash_values)
    cur = await db.execute(
        f"""SELECT music_id, COUNT(*) AS votes
            FROM music_fingerprint
            WHERE music_hash IN ({placeholders})
            GROUP BY music_id
            ORDER BY votes DESC
            LIMIT ?""",
        (*hash_values, limit),
    )
    rows = await cur.fetchall()
    await cur.close()
    return [row["music_id"] for row in rows]


async def add_history(db: aiosqlite.Connection, firebase_uid: str, music_id: int):
    await db.execute(
        "INSERT INTO history (firebase_uid, music_id) VALUES (?, ?)",
        (firebase_uid, music_id),
    )
    await db.commit()


async def fetch_history(db: aiosqlite.Connection, firebase_uid: str, limit: int = 50):
    cur = await db.execute(
        _SONG_SELECT
        + """ JOIN history h ON h.music_id = m.music_id
              WHERE h.firebase_uid = ?
              GROUP BY h.id
              ORDER BY h.discovered_at DESC, h.id DESC
              LIMIT ?""",
        (firebase_uid, limit),
    )
    rows = await cur.fetchall()
    await cur.close()
    return [_row_to_song(r) for r in rows]


async def get_lyrics(db: aiosqlite.Connection, music_id: int):
    cur = await db.execute("SELECT lyrics FROM music WHERE music_id = ?", (music_id,))
    row = await cur.fetchone()
    await cur.close()
    if row is None or row["lyrics"] is None:
        return ""
    return row["lyrics"]
