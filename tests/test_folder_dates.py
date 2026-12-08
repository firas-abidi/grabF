# group: offline
"""After a download, grabF's own folder (and the kind folder) get the current date, so grabF sorts to the top of Downloads."""
import os
import time
from pathlib import Path

from helpers import WORK  # grabF on the path, settings in a temp folder
import app

ok = lambda c, m: print(("PASS " if c else "FAIL ") + m, flush=True)
app.push = lambda e, d: None
app.notify = lambda *a: None

downloads = WORK / "Downloads"
base = downloads / "grabF"
for sub in ("videos", "audio", "photos"):
    (base / sub).mkdir(parents=True, exist_ok=True)
other = downloads / "something else"
other.mkdir()
app.write_settings({**app.DEFAULTS, "out": str(base)})

old = time.time() - 30 * 86400  # a month ago
for p in (downloads, base, base / "videos", base / "audio", base / "photos", other):
    os.utime(p, (old, old))

video = base / "videos" / "clip.mp4"
video.write_bytes(b"\0" * 10)
os.utime(base / "videos", (old, old))  # as if the file arrived a month ago too
before = time.time() - 1
app.finish("j1", [str(video)], {"url": "https://youtu.be/x", "mode": "video", "title": "clip"})

recent = lambda p: os.path.getmtime(p) >= before
ok(recent(base), "the grabF folder gets today's date after a download")
ok(recent(base / "videos"), "and so does the videos folder the file landed in")
ok(not recent(base / "audio") and not recent(base / "photos"), "folders nothing landed in keep their date")
ok(not recent(other) and not recent(downloads), "nothing outside grabF's folder is touched")

# a playlist lands one level deeper: grabF\videos\My playlist\01 - x.mp4
nested = base / "videos" / "My playlist"
nested.mkdir()
song = nested / "01 - x.mp4"
song.write_bytes(b"\0" * 10)
for p in (base, base / "videos", nested):
    os.utime(p, (old, old))
app.finish("j2", [str(song)], {"url": "https://youtu.be/y", "mode": "video", "title": "x"})
ok(all(recent(p) for p in (base, base / "videos", nested)), "playlists: every folder up to grabF's is refreshed")

# a file saved outside the 'saving to' folder (the folder was changed mid-download): nothing is touched there
elsewhere = WORK / "elsewhere"
elsewhere.mkdir()
stray = elsewhere / "y.mp4"
stray.write_bytes(b"\0" * 10)
os.utime(elsewhere, (old, old))
app.finish("j3", [str(stray)], {"url": "https://youtu.be/z", "mode": "video", "title": "y"})
ok(not recent(elsewhere), "folders outside 'saving to' are never touched")
