# group: network
"""A real Spotify song, end to end: read from Spotify's embed page, matched on YouTube Music, saved as mp3 with
Spotify's title, artist, release year and cover in the file."""
from pathlib import Path

from helpers import WORK  # grabF on the path, settings in a temp folder
import app

ok = lambda c, m: print(("PASS " if c else "FAIL ") + m, flush=True)
events = []
app.push = lambda e, d: events.append((e, d))
app.notify = lambda *a: None
app.write_settings({**app.DEFAULTS, "out": str(WORK / "grabF")})

URL = "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT"
kind, sid = app.spotify_link(URL)
info = app.spotify_summary(kind, app.spotify_entity(kind, sid))
ok(info["title"] == "Never Gonna Give You Up" and info["by"] == "Rick Astley", "Spotify's details are read from the embed page")
ok(info["match"]["url"].startswith("https://music.youtube.com/watch?v=") and abs(info["match"]["secs"] - 213) <= 3,
   f"the match is a YouTube Music song of the same length ({info['match']['title']}, {info['match']['secs']}s)")

req = app.clean_request({"url": URL, "mode": "audio", "afmt": "mp3", "kbps": 320})
job = app.SpotifyJob("spdl", req, {**app.load_settings(), "out": str(WORK / "grabF" / "audio")})
app.JOBS["spdl"] = job
job.run()
done = [d for e, d in events if e == "done"]
ok(done and done[0]["name"] == "Rick Astley - Never Gonna Give You Up.mp3", "saved as 'Artist - Title.mp3' in the audio folder")
if done:
    from mutagen.id3 import ID3
    tags = ID3(done[0]["files"][0])
    ok(str(tags.get("TIT2")) == "Never Gonna Give You Up" and str(tags.get("TPE1")) == "Rick Astley", "title and artist come from Spotify")
    ok(str(tags.get("TDRC") or "").startswith("1987"), f"the year is Spotify's release year, not YouTube's upload date ({tags.get('TDRC')})")
    ok(bool(tags.getall("APIC")), "Spotify's cover is inside the file")
    ok(Path(done[0]["files"][0]).stat().st_size > 2_000_000, "a full song, not a snippet")
