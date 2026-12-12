"""Helpers the guitar practice page cannot do from the browser.

GET /import?url=<page> answers {"title", "artist", "text"}: text is ChordPro (chordsworld) or chords over words
(Ultimate Guitar), which the page converts to ChordPro before saving. Only the sites in SITES are fetched: a
fixed list keeps the server from being used to reach arbitrary or internal addresses.

GET /music-search?q=<words> answers [{"path", "title", "artist", "album"}]: audio files in the music library whose
path contains every word. path is relative to the library, which nginx serves read-only at /music/.

GET /versions?q=<title> answers [{"type", "artist", "song", "part", "version", "rating", "votes", "url"}]: the chord
and tab versions Ultimate Guitar lists for that title; each url can then go to /import.

GET /lyrics?title=<song>&duration=<seconds> answers [{"artist", "album", "duration", "lrc"}]: synced lyrics from
LRCLIB (lrclib.net, free, no key) for recordings within 3 s of that length. The page picks the one that matches its
sheet and uses the line times to follow along. Only the title is sent to LRCLIB.

Env: GUITAR_IMPORT_PORT (listens on 127.0.0.1; nginx proxies to it), GUITAR_MUSIC_DIR (optional).
"""

import html
import json
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_BYTES = 5 * 1024 * 1024
TIMEOUT_S = 15
# Both sites serve a reduced page to unknown clients; a browser user agent gets the full sheet.
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"


class ImportFailed(Exception):
    """A failure to show the user as is."""


class NotFound(ImportFailed):
    """The site answered 404."""


def ultimate_guitar(page: str) -> dict:
    m = re.search(r'class="js-store" data-content="([^"]*)"', page)
    if not m:
        raise ImportFailed("Ultimate Guitar changed its page layout: no song data found.")
    data = json.loads(html.unescape(m.group(1)))["store"]["page"]["data"]
    tab = data.get("tab") or {}
    try:
        content = data["tab_view"]["wiki_tab"]["content"]
    except (KeyError, TypeError):
        raise ImportFailed("This Ultimate Guitar page has no text chords (Pro and Official tabs are not supported).")
    text = re.sub(r"\[/?(ch|tab)\]", "", content).replace("\r", "")
    capo = (data["tab_view"].get("meta") or {}).get("capo")
    if capo:  # the chords are capo shapes; without this line the sheet sounds in the wrong key
        text = f"Capo {capo}\n\n{text}"
    return {"title": tab.get("song_name", ""), "artist": tab.get("artist_name", ""), "text": text}


def chordsworld(page: str) -> dict:
    start = page.find("<div class='chord-short-code-wrap'>")
    if start < 0:
        raise ImportFailed("chordsworld changed its page layout: no chord sheet found.")
    end = page.find("</div>", start)
    block = page[start:end]
    block = re.sub(r"<music-part>(.*?)</music-part>", lambda m: f"\n{{comment: {m.group(1)}}}\n", block)
    block = re.sub(r"<c-\d+>(.*?)</c-\d+>", r"[\1]", block)
    block = block.replace('<i class="chord-space"></i>', " ")
    block = re.sub(r"<br\s*/?>", "\n", block)
    text = html.unescape(re.sub(r"<[^>]+>", "", block))
    text = "\n".join(line.rstrip() for line in text.split("\n")).strip() + "\n"

    title, artist = "", ""
    h1 = re.search(r'<h1 class="entry-title"[^>]*>(.*?)</h1>', page, re.S)
    if h1:
        heading = re.sub(r"\s+Chords\s*$", "", html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip())
        artist, _, title = heading.rpartition(" - ")
    if title:
        text = f"{{title: {title}}}\n{{artist: {artist}}}\n" + text
    return {"title": title, "artist": artist, "text": text}


SITES = {
    "tabs.ultimate-guitar.com": ultimate_guitar,
    "chordsworld.com": chordsworld,
    "www.chordsworld.com": chordsworld,
}


def import_url(url: str, fetch=None) -> dict:
    parts = urllib.parse.urlsplit(url.strip())
    parser = SITES.get(parts.hostname or "")
    if parts.scheme != "https" or parser is None:
        raise ImportFailed(
            "Paste a link from Ultimate Guitar (tabs.ultimate-guitar.com) or chordsworld.com. Other sites aren't supported yet."
        )
    page = (fetch or fetch_page)(urllib.parse.urlunsplit(parts))
    result = parser(page)
    if not result["text"].strip():
        raise ImportFailed("The page had no chords in it.")
    return result


def fetch_page(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            body = resp.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        raise (NotFound if e.code == 404 else ImportFailed)(f"The site answered HTTP {e.code} for that link.")
    except (urllib.error.URLError, TimeoutError) as e:
        raise ImportFailed(f"Couldn't reach the site: {getattr(e, 'reason', e)}")
    if len(body) > MAX_BYTES:
        raise ImportFailed("That page is too big to be a chord sheet.")
    return body.decode("utf-8", errors="replace")


UG_SEARCH = "https://www.ultimate-guitar.com/search.php?"
UG_TEXT_TYPES = {"Chords", "Tabs"}


def versions(title: str, fetch=None) -> list[dict]:
    """Ultimate Guitar's text chord and tab versions of songs with this title, every artist: the page picks the
    artist. Pro and Official versions are left out: their files need a signed-in account."""
    if not title.strip():
        raise ImportFailed("Need the song's title to look for versions.")
    try:
        page = (fetch or fetch_page)(UG_SEARCH + urllib.parse.urlencode({"search_type": "title", "value": title}))
    except NotFound:  # Ultimate Guitar answers a search with no results with 404
        return []
    m = re.search(r'class="js-store" data-content="([^"]*)"', page)
    if not m:
        raise ImportFailed("Ultimate Guitar changed its search page: no results found.")
    results = json.loads(html.unescape(m.group(1)))["store"]["page"]["data"].get("results") or []
    return [
        {
            "type": r["type"],
            "artist": r.get("artist_name", ""),
            "song": r.get("song_name", ""),
            "part": r.get("part") or "",
            "version": r.get("version") or 1,
            "rating": round(r.get("rating") or 0, 2),
            "votes": r.get("votes") or 0,
            "url": r["tab_url"],
        }
        for r in results
        if r.get("type") in UG_TEXT_TYPES and urllib.parse.urlsplit(r.get("tab_url", "")).hostname in SITES
    ]


LRCLIB_SEARCH = "https://lrclib.net/api/search?"
DURATION_SLACK_S = 3


def lyrics(title: str, duration: float, fetch=None) -> list[dict]:
    """Synced lyrics of recordings of this title whose length is within DURATION_SLACK_S of the song's."""
    if not title.strip() or duration <= 0:
        raise ImportFailed("Need the song's title and length to look up its lyrics.")
    found = json.loads((fetch or fetch_page)(LRCLIB_SEARCH + urllib.parse.urlencode({"track_name": title})))
    return [
        {"artist": r.get("artistName", ""), "album": r.get("albumName", ""), "duration": r["duration"], "lrc": r["syncedLyrics"]}
        for r in found
        if r.get("syncedLyrics") and isinstance(r.get("duration"), (int, float)) and abs(r["duration"] - duration) <= DURATION_SLACK_S
    ]


AUDIO_EXT = {".mp3", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac", ".wav"}
INDEX_TTL_S = 300


def words(text: str) -> list[str]:
    """Lowercase words without accents or punctuation: "Freakin’ Out" and "freakin out" match."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^\w\s]|_", "", re.sub(r"[-/.]", " ", text)).split()


def search(paths: list[str], query: str, limit: int = 8) -> list[dict]:
    wanted = words(query)
    if not wanted:
        return []
    hits = []
    for path in paths:
        have = set(words(path))
        if all(w in have for w in wanted):
            parts = path.split("/")
            title = os.path.splitext(parts[-1])[0]
            # Libraries are usually laid out Artist/Album/track; a hit in the file name ranks above one only in the folders.
            in_title = sum(w in set(words(title)) for w in wanted)
            hits.append((-in_title, len(path), {
                "path": path,
                "title": title,
                "artist": parts[0] if len(parts) > 2 else "",
                "album": parts[1] if len(parts) > 2 else "",
            }))
    hits.sort(key=lambda h: (h[0], h[1]))
    return [h[2] for h in hits[:limit]]


class MusicIndex:
    """Relative paths of the library's audio files, re-read at most every INDEX_TTL_S."""

    def __init__(self, root: str):
        self.root = root
        self.paths: list[str] = []
        self.read_at = 0.0
        self.lock = threading.Lock()

    def get(self) -> list[str]:
        with self.lock:
            if time.monotonic() - self.read_at > INDEX_TTL_S:
                found = []
                for dirpath, _, files in os.walk(self.root):
                    for f in files:
                        if os.path.splitext(f)[1].lower() in AUDIO_EXT:
                            found.append(os.path.relpath(os.path.join(dirpath, f), self.root))
                self.paths = sorted(found)
                self.read_at = time.monotonic()
            return self.paths


MUSIC = MusicIndex(os.environ["GUITAR_MUSIC_DIR"]) if os.environ.get("GUITAR_MUSIC_DIR") else None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parts = urllib.parse.urlsplit(self.path)
        query = urllib.parse.parse_qs(parts.query)
        if parts.path == "/music-search" and MUSIC is not None:
            self.send_json(200, search(MUSIC.get(), query.get("q", [""])[0]))
            return
        if parts.path == "/versions":
            try:
                self.send_json(200, versions(query.get("q", [""])[0]))
            except ImportFailed as e:
                self.send_json(400, {"error": str(e)})
            except Exception as e:  # noqa: BLE001 - logged and shown; the song keeps the versions it has
                self.log_error("versions search failed: %r", e)
                self.send_json(502, {"error": f"Couldn't search for versions ({type(e).__name__})."})
            return
        if parts.path == "/lyrics":
            try:
                self.send_json(200, lyrics(query.get("title", [""])[0], float(query.get("duration", ["0"])[0])))
            except (ImportFailed, ValueError) as e:
                self.send_json(400, {"error": str(e)})
            except Exception as e:  # noqa: BLE001 - logged and shown; following along still works without lyrics
                self.log_error("lyrics lookup failed: %r", e)
                self.send_json(502, {"error": f"Couldn't look up the lyrics ({type(e).__name__})."})
            return
        if parts.path != "/import":
            self.send_json(404, {"error": "Not found"})
            return
        url = query.get("url", [""])[0]
        try:
            self.send_json(200, import_url(url))
        except ImportFailed as e:
            self.send_json(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001 - logged and shown; the page must say why an import failed
            self.log_error("import of %s failed: %r", url, e)
            self.send_json(502, {"error": f"Couldn't read that page ({type(e).__name__}). The site may have changed."})

    def send_json(self, status: int, body: dict | list):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    port = int(os.environ["GUITAR_IMPORT_PORT"])
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
