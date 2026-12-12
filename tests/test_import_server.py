"""Import server parsing and refusals, against small pages shaped like the real sites (made-up lyrics)."""

import html
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import import_server as s  # noqa: E402

UG_DATA = {
    "store": {"page": {"data": {
        "tab": {"song_name": "Corner Lights", "artist_name": "The Examples"},
        "tab_view": {"wiki_tab": {"content": "[Verse]\r\n[tab][ch]C[/ch]          [ch]Am[/ch]\r\nWalking to the corner[/tab]"}},
    }}}
}
UG_PAGE = f'<html><div class="js-store" data-content="{html.escape(json.dumps(UG_DATA))}"></div></html>'

CW_PAGE = (
    '<h1 class="entry-title" itemprop="headline">The Examples - Corner Lights Chords</h1>'
    "<div class='chord-short-code-wrap'><span class=\"lystyle\"></span><music-part>Verse</music-part>"
    '<span class="chord-wrap-chord"><span class="chord-wrap-chord"><c-2>C</c-2></span></span>Walking to the '
    '<span class="chord-wrap-chord"><span class="chord-wrap-chord"><c-2>Am</c-2></span></span>corner<br/>'
    '<span class="chord-wrap-chord"><span class="chord-wrap-chord"><c-2>G</c-2></span></span>'
    '<i class="chord-space"></i>Rock &amp; roll<br/></div><div>unrelated</div>'
)


def fetched(page):
    return lambda url: page


class ImportTest(unittest.TestCase):
    def test_ultimate_guitar(self):
        r = s.import_url("https://tabs.ultimate-guitar.com/tab/the-examples/corner-lights-chords-1", fetch=fetched(UG_PAGE))
        self.assertEqual((r["title"], r["artist"]), ("Corner Lights", "The Examples"))
        self.assertEqual(r["text"], "[Verse]\nC          Am\nWalking to the corner")

    def test_ultimate_guitar_capo(self):
        data = json.loads(json.dumps(UG_DATA))
        data["store"]["page"]["data"]["tab_view"]["meta"] = {"capo": 2}
        page = f'<div class="js-store" data-content="{html.escape(json.dumps(data))}"></div>'
        r = s.import_url("https://tabs.ultimate-guitar.com/tab/x", fetch=fetched(page))
        self.assertEqual(r["text"], "Capo 2\n\n[Verse]\nC          Am\nWalking to the corner")

    def test_ultimate_guitar_without_text_chords(self):
        page = UG_PAGE.replace("wiki_tab", "other")
        with self.assertRaisesRegex(s.ImportFailed, "no text chords"):
            s.import_url("https://tabs.ultimate-guitar.com/tab/x", fetch=fetched(page))

    def test_chordsworld(self):
        r = s.import_url("https://chordsworld.com/the-examples-corner-lights-chords/", fetch=fetched(CW_PAGE))
        self.assertEqual((r["title"], r["artist"]), ("Corner Lights", "The Examples"))
        self.assertEqual(
            r["text"],
            "{title: Corner Lights}\n{artist: The Examples}\n{comment: Verse}\n[C]Walking to the [Am]corner\n[G] Rock & roll\n",
        )

    def test_layout_change_is_reported(self):
        with self.assertRaisesRegex(s.ImportFailed, "changed its page layout"):
            s.import_url("https://chordsworld.com/x/", fetch=fetched("<html></html>"))

    def test_only_known_https_sites_are_fetched(self):
        def must_not_fetch(url):
            raise AssertionError(f"fetched {url}")

        for url in [
            "http://tabs.ultimate-guitar.com/tab/x",
            "https://127.0.0.1:8070/library/",
            "https://example.com/chords",
            "https://tabs.ultimate-guitar.com.evil.example/tab/x",
            "file:///etc/passwd",
            "",
        ]:
            with self.subTest(url=url), self.assertRaisesRegex(s.ImportFailed, "Paste a link"):
                s.import_url(url, fetch=must_not_fetch)


class VersionsTest(unittest.TestCase):
    def test_text_versions_only(self):
        results = [
            {"type": "Chords", "artist_name": "The Examples", "song_name": "Corner Lights", "part": "", "version": 1,
             "rating": 4.861, "votes": 120, "tab_url": "https://tabs.ultimate-guitar.com/tab/the-examples/corner-lights-chords-1"},
            {"type": "Tabs", "artist_name": "The Examples", "song_name": "Corner Lights", "part": "intro", "version": 2,
             "rating": 4.5, "votes": 3, "tab_url": "https://tabs.ultimate-guitar.com/tab/the-examples/corner-lights-tabs-2"},
            {"type": "Pro", "artist_name": "The Examples", "song_name": "Corner Lights", "version": 1,
             "tab_url": "https://tabs.ultimate-guitar.com/tab/the-examples/corner-lights-guitar-pro-3"},
            {"type": "Chords", "artist_name": "Elsewhere", "song_name": "Corner Lights", "version": 1,
             "tab_url": "https://example.com/corner-lights"},
        ]
        data = {"store": {"page": {"data": {"results": results}}}}
        asked = []

        def fetch(url):
            asked.append(url)
            return f'<div class="js-store" data-content="{html.escape(json.dumps(data))}"></div>'

        r = s.versions("Corner Lights", fetch=fetch)
        self.assertEqual([(v["type"], v["part"], v["version"], v["rating"], v["votes"]) for v in r],
                         [("Chords", "", 1, 4.86, 120), ("Tabs", "intro", 2, 4.5, 3)])
        self.assertEqual(asked, ["https://www.ultimate-guitar.com/search.php?search_type=title&value=Corner+Lights"])

    def test_needs_a_title(self):
        with self.assertRaises(s.ImportFailed):
            s.versions("  ", fetch=fetched(""))

    def test_no_results_is_an_empty_list(self):
        def not_found(url):
            raise s.NotFound("The site answered HTTP 404 for that link.")

        self.assertEqual(s.versions("Nothing Like It", fetch=not_found), [])


class LyricsTest(unittest.TestCase):
    def test_only_synced_lyrics_of_the_same_length(self):
        asked = []
        found = [
            {"artistName": "The Examples", "albumName": "A", "duration": 201.0, "syncedLyrics": "[00:01.00] hi"},
            {"artistName": "The Examples", "albumName": "Live", "duration": 260.0, "syncedLyrics": "[00:01.00] hi"},
            {"artistName": "Others", "albumName": "B", "duration": 200.0, "syncedLyrics": None},
        ]

        def fetch(url):
            asked.append(url)
            return json.dumps(found)

        r = s.lyrics("Corner Lights", 202, fetch=fetch)
        self.assertEqual(r, [{"artist": "The Examples", "album": "A", "duration": 201.0, "lrc": "[00:01.00] hi"}])
        self.assertEqual(asked, ["https://lrclib.net/api/search?track_name=Corner+Lights"])

    def test_needs_title_and_length(self):
        with self.assertRaises(s.ImportFailed):
            s.lyrics("", 200, fetch=fetched("[]"))
        with self.assertRaises(s.ImportFailed):
            s.lyrics("Corner Lights", 0, fetch=fetched("[]"))


class MusicSearchTest(unittest.TestCase):
    PATHS = [
        "The Examples/Corner Lights (2021)/03 - Corner Lights.flac",
        "The Examples/Corner Lights (2021)/04 - Freakin’ Out.mp3",
        "Freakin Out Collective/Debut/01 - Intro.mp3",
        "Beyoncé/Lemonade/01 - Pray You Catch Me.m4a",
    ]

    def test_ignores_case_punctuation_and_accents(self):
        self.assertEqual([h["title"] for h in s.search(self.PATHS, "freakin out")][0], "04 - Freakin’ Out")
        self.assertEqual(s.search(self.PATHS, "beyonce pray")[0]["artist"], "Beyoncé")

    def test_title_hits_rank_above_folder_hits(self):
        hits = s.search(self.PATHS, "Freakin Out")
        self.assertEqual([h["title"] for h in hits], ["04 - Freakin’ Out", "01 - Intro"])
        self.assertEqual((hits[0]["artist"], hits[0]["album"]), ("The Examples", "Corner Lights (2021)"))

    def test_every_word_must_match(self):
        self.assertEqual(s.search(self.PATHS, "corner lights missing"), [])
        self.assertEqual(s.search(self.PATHS, "  "), [])


if __name__ == "__main__":
    unittest.main()
