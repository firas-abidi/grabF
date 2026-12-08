# group: offline
"""Spotify links: reading Spotify's embed data, matching on YouTube Music, and routing downloads. No network:
Spotify's and YouTube Music's answers are stood in for."""
import types
from pathlib import Path

from helpers import WORK  # grabF on the path, settings in a temp folder
import app

ok = lambda c, m: print(("PASS " if c else "FAIL ") + m, flush=True)

# --- links ---
ok(app.spotify_link("https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT?si=abc") == ("track", "4cOdK2wGLETKBW3PvgPWqT"),
   "a track link is recognised, share codes ignored")
ok(app.spotify_link("https://open.spotify.com/intl-fr/album/5Z9iiGl2FcIfa3BMiv6OIw") == ("album", "5Z9iiGl2FcIfa3BMiv6OIw"),
   "a localised album link is recognised")
ok(app.spotify_link("https://open.spotify.com/playlist/37i9dQZF1DX4UtSsGT1Sbe")[0] == "playlist", "a playlist link is recognised")
ok(not app.spotify_link("https://open.spotify.com/artist/0gxyHStUsqpMadRV0Di1Qt") and not app.spotify_link("https://evil.example/track/x"),
   "artists and other sites are not treated as Spotify songs")

# --- reading Spotify's embed data ---
TRACK = {"name": "Never Gonna Give You Up", "id": "4cOdK2wGLETKBW3PvgPWqT", "duration": 213573,
         "artists": [{"name": "Rick Astley"}], "releaseDate": {"isoString": "1987-11-12T00:00:00Z"},
         "visualIdentity": {"image": [{"url": "https://i.scdn.co/small.jpg", "maxWidth": 64},
                                      {"url": "https://i.scdn.co/big.jpg", "maxWidth": 640}]}}
PLAYLIST = {"name": "All Out 80s", "subtitle": "Spotify", "trackList": [
    {"title": "Take on Me", "subtitle": "a-ha", "duration": 225280},
    {"title": "Under Pressure", "subtitle": "Queen,\xa0David Bowie", "duration": 248000},
    {"title": "", "subtitle": "nobody", "duration": 1000}] + [{"title": f"Song {n}", "subtitle": "X", "duration": 200000} for n in range(97)],
    "coverArt": {"sources": [{"url": "https://i.scdn.co/pl.jpg", "width": 300}]}}
t = app.spotify_tracks("track", TRACK)
ok(t == [{"i": 1, "title": "Never Gonna Give You Up", "artists": ["Rick Astley"], "secs": 214}], "a track: title, artists, length")
p = app.spotify_tracks("playlist", PLAYLIST)
ok(p[1]["artists"] == ["Queen", "David Bowie"] and p[1]["i"] == 2, "several artists are split, positions kept")
ok(all(x["title"] for x in p) and p[2]["i"] == 4, "an entry with no title is skipped without renumbering the others")
ok(app.spotify_cover(TRACK) == "https://i.scdn.co/big.jpg" and app.spotify_cover(PLAYLIST) == "https://i.scdn.co/pl.jpg",
   "the biggest cover picture is used")


# --- matching on YouTube Music ---
class FakeYTM:
    def __init__(self, results):
        self.results, self.queries = results, []

    def search(self, query, filter=None, limit=10):
        self.queries.append((query, filter))
        return self.results


def song(title, artist, secs, vid):
    return {"title": title, "artists": [{"name": artist}], "duration_seconds": secs, "videoId": vid}


app._ytm = FakeYTM([song("Total Eclipse of the Heart (Re-Recorded)", "Bonnie Tyler", 275, "rerec"),
                    song("Total Eclipse of the Heart", "Bonnie Tyler", 268, "orig"),
                    song("Total Eclipse of the Heart (Live)", "Bonnie Tyler", 290, "live")])
m = app.youtube_music_match("Total Eclipse of the Heart", ["Bonnie Tyler"], 267)
ok(m and m["url"].endswith("v=orig"), "the original recording wins over re-recorded and live versions")
ok(app._ytm.queries[-1] == ("Bonnie Tyler Total Eclipse of the Heart", "songs"), "only YouTube Music's song catalog is searched")
app._ytm = FakeYTM([song("Africa (Live)", "Toto", 330, "live"), song("Africa", "Toto", 295, "orig")])
m = app.youtube_music_match("Africa (Live)", ["TOTO"], 331)
ok(m and m["url"].endswith("v=live"), "a live version is picked when Spotify's own title says live")
app._ytm = FakeYTM([song("Material Girl (2024 Remaster)", "Madonna", 243, "rm")])
m = app.youtube_music_match("Material Girl - 2024 Remaster", ["Madonna"], 242)
ok(m and m["url"].endswith("v=rm"), "'- 2024 Remaster' and '(2024 Remaster)' count as the same song")
app._ytm = FakeYTM([song("Take on Me", "a-ha", 400, "long")])
ok(app.youtube_music_match("Take on Me", ["a-ha"], 225) is None, "a match whose length is clearly different is refused")
app._ytm = FakeYTM([song("Something Else Entirely", "Someone", 225, "x")])
ok(app.youtube_music_match("Take on Me", ["a-ha"], 225) is None, "nothing similar: no match rather than a wrong song")

# --- reading a link ---
app.WINDOW = types.SimpleNamespace(get_current_url=lambda: "http://127.0.0.1:1/i", real_url="http://127.0.0.1:1/i")
api = app.Api()
app.spotify_entity = lambda kind, sid: TRACK if kind == "track" else PLAYLIST
app.youtube_music_match = lambda title, artists, secs: {"url": "https://music.youtube.com/watch?v=orig", "title": title,
                                                        "artist": artists[0], "secs": secs}
r = api.probe.__wrapped__(api, "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT")
ok(r["ok"] and r["info"]["kind"] == "audio" and r["info"]["spotify"] == "track" and r["info"]["match"]["url"].endswith("orig"),
   "a Spotify song reads as audio, with its YouTube Music match")
r = api.probe.__wrapped__(api, "https://open.spotify.com/playlist/37i9dQZF1DX4UtSsGT1Sbe")
i = r["info"]
ok(r["ok"] and i["kind"] == "playlist" and i["audio_only"] and i["count"] == 99 and i["capped"],
   "a playlist reads as a list of songs, flagged when Spotify capped it at 100")
ok(i["items"][1]["title"] == "Queen, David Bowie - Under Pressure", "each song is listed as 'Artist - Title'")
app.youtube_music_match = lambda *a: None
r = api.probe.__wrapped__(api, "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT")
ok(not r["ok"] and r["error"] == app.SPOTIFY_NOT_FOUND, "a song missing from YouTube Music says so plainly")


def broken(kind, sid):
    raise RuntimeError("Spotify didn't share this one. It may be private, removed or not available in your country.")


app.spotify_entity = broken
r = api.probe.__wrapped__(api, "https://open.spotify.com/playlist/37i9dQZF1DX4UtSsGT1Sbe")
ok(not r["ok"] and "private" in r["error"], "a private or removed playlist gets a plain message")

# --- downloading ---
started = []
real_thread = app.threading.Thread
app.threading.Thread = lambda target, daemon: types.SimpleNamespace(start=lambda: started.append(target.__self__))
app.write_settings({**app.DEFAULTS, "out": str(WORK / "grabF")})
api.download.__wrapped__(api, "sp1", {"url": "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT", "mode": "video"})
app.threading.Thread = real_thread
job = started[-1]
ok(isinstance(job, app.SpotifyJob) and job.req["mode"] == "audio" and Path(job.cfg["out"]).name == "audio",
   "a Spotify download is always audio, saved in the audio folder")
app.JOBS.clear()

# a playlist job: numbered names in the playlist's folder, unmatched songs skipped, the rest still saved
events = []
app.push = lambda e, d: events.append((e, d))
app.notify = lambda *a: None
app.spotify_entity = lambda kind, sid: PLAYLIST
app.youtube_music_match = lambda title, artists, secs: None if title == "Take on Me" else {"url": "u", "title": title, "artist": "", "secs": secs}
names = []


def fake_song(self, url, name, t, album, cover, year, n, of):
    f = Path(self.cfg["out"]) / f"{name}.mp3"
    f.write_bytes(b"\0" * 10)
    names.append(f.name)
    return [str(f)]


app.SpotifyJob.one_song = fake_song
req = app.clean_request({"url": "https://open.spotify.com/playlist/37i9dQZF1DX4UtSsGT1Sbe", "mode": "audio", "playlist": True,
                         "items": [1, 2, 4]})
cfg = {**app.load_settings(), "out": str(WORK / "grabF" / "audio")}
job = app.SpotifyJob("sp2", req, cfg)
app.JOBS["sp2"] = job
job.run()
done = [d for e, d in events if e == "done" and d["id"] == "sp2"]
ok(names == ["02 - Queen, David Bowie - Under Pressure.mp3", "04 - X - Song 0.mp3"], f"only the ticked songs, numbered in Spotify's order ({names})")
ok(done and done[0]["skipped"] == 1 and len(done[0]["files"]) == 2, "the song YouTube Music doesn't have is skipped, the rest are saved")
ok(Path(done[0]["files"][0]).parent.name == "All Out 80s", "a playlist gets its own folder inside audio")
