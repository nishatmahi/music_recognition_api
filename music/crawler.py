"""
    TODO:
        # Fetch music from database.
        # Generate hash.
        # Iteratively push hash to the db.
"""
from .fingerprint import FingerprintPipeline


class MusicCrawler:

    def __init__(self):
        self.fingerprint_generator = FingerprintPipeline()

    def songdownload(self):
        from pytube import YouTube  # lazy import: optional dependency
        yt = YouTube('http://youtube.com/watch?v=2lAe1cqCOXo')
        return yt.title

    def read_music(self):  # read from db.
        pass

    def make_fingerprint(self, audio_path):
        return self.fingerprint_generator.fingerprint(audio_path)
