# guitar-practice

A practice page for learning guitar, made to be read from the couch on a TV and driven by a keyboard or a page-turner pedal.

- **Keys (`?`):** a list of every key on the screen you're on. Keys on buttons are read off their badges, so the list follows the page; keys without a button (arrows, riff numbers, `S`/`W`, scrolling) are listed in `MORE_KEYS`. `?` or Esc closes it.

- **Home:** foundations first, then songs. 1. Foundations: how many chords you know, which to learn next, Learn chords (`L`, focused on load), the one-minute changes drill (`D`) and today's practice. 2. Play songs: songs whose every chord you've ticked come first (✓ ready), the others say which chords to learn; pick up the last song you opened, and every song with badges for what it has: the original recording, the split tracks, a chord sheet, a tab, synced lyrics and riffs, and how hard it is (Easy, Medium, Hard). Easiest first (`R`) ranks the list from easiest to hardest.
- **Difficulty:** a chord scores a point per finger, a point per fret of stretch, three for a barre and one for playing up the neck (Em 2, C 5, F 9; Easy up to 4, Hard from 8). A song scores its hardest chord, plus half a point per chord in it, plus a point per 10 chord changes a minute in the recording (Easy up to 10, Hard over 13: on 15 songs, open-chord songs came to 8-10 and songs with a barre chord to 13 or more). The chords are the sheet's, as written, else the detected ones.
- **Song screen:** the chord sheet or the tab, with one bar along the bottom: Play, the seek bar, the track to hear (Full song `O`, Band without guitar `N`, Guitar only `G`, Tab playback `Y`), speed (`,` `.`), volume (`;` `'`), loop and riffs. Every key shows on its button. The speed trainer, count-in, metronome and practice timer sit in a Practice tools drawer. Editing chords and replacing the song file or tab live in the Edit menu.
- **Hear a chord:** ▶ beside any chord shape (the Learn cards, the shapes beside the sheet and tab, the chord-changes drill) strums it at its real pitches, low string to high, with the steel-string acoustic guitar from the tab's soundfont, at the Volume setting. The site build plays every note (low E to fret 24 on the high e, `notes_midi.py`) through the soundfont with fluidsynth into one file, `vendor/guitar-notes.ogg`, which the page slices.
- **Capo:** the song shows the capo its sheet asks for ("Capo 3" next to the title and on the song list), or the shown tab part's capo on the tab; "No capo" when there is none.
- **Learn chords (`L`):** a guide to reading chord diagrams (strings, frets, dots and finger numbers, ○, ×, barres, "3fr"; Em, C, Bm and G5 worked through; open until you close it), then the chord library every guitarist needs (first chords, sevenths and sus chords, power chords, barre chords), then the chords your songs use, easiest first (or most used first), with a tick for each one you know; it tells you which chord to learn next and which songs you already know every chord of. Then your songs ranked easiest to hardest, with why (hardest chord, how many chords, changes a minute), how to read a chord diagram, tab and a chord sheet, and the one-minute chord changes drill.

- **Versions:** a song can hold many chord sheets and tabs, because no one version fits everyone. Edit ▸ Find versions online downloads every chord and text-tab version Ultimate Guitar has of the song (by the artist saved for the song, else the one most people voted on); Guitar Pro files from other sites can sit beside them. A Version list on the sheet and on the tab switches between them, and your pick is kept per song. Without a pick: your own sheet if there is one, else the best-rated chords (stars pulled towards 3.5 when few people voted). The chords detected in the recording are a version too, shown only when you pick it: a machine's guess.
- **Chords:** paste a link from Ultimate Guitar or chordsworld, or paste the sheet itself. Shows finger diagrams for every chord (Shapes, H, also draws each one on the sheet over its name, for beginners), changes key, scales the text. ASCII tab in a sheet stays lined up.
- **Tabs:** Guitar Pro (gp3 to gp7, gpx) and MusicXML files as notation, with playback through the [GeneralUser GS](https://schristiancollins.com/generaluser.php) soundfont, speed and bar loops; a Track menu picks which part to show when the file has several (it starts on the first guitar) ([alphaTab](https://alphatab.net)).
- **The tab follows the track:** pick a backing track (full song, band without guitar, guitar only) on the tab and the recording plays while the tab's cursor follows it; Tab playback plays the notes alone instead. Each bar is placed by aligning the tab's notes to the detected chords (any key shift; the recording may have an intro or fade-out the tab lacks), else the tab is stretched evenly over the track. Behind? Press `S` on a bar's first beat to pin it. Ahead? `W` pins the bar before the lit one to now, one bar back per press. Clear pins undoes them. The chord shapes and the detected chord show beside the tab. While a track plays, the chord being played shows big at the top of the shapes rail, with the next one under it and its small shape lit (on a followed sheet, the sheet's chord, so capo shapes stay right). Measured on Free Bird (9 min, tempo changes): sung lines start within 0.4 s of their synced lyrics wherever the tab has a phrase start; an even stretch is 2.8 s off at the median.
- **Backing tracks:** upload any song file, or pick one from your music library, and [Demucs](https://github.com/facebookresearch/demucs) splits it into "band without guitar" and "guitar only". Slow down without changing pitch, loop a section, mark riffs (`B`; jump with 1-9, loop from one riff to the next). Switching between the tracks keeps your place, loop and speed: O full song, N band without guitar, G guitar only.
- **Amp presets:** each song shows where to set your amp: Clean or Drive (the drive channel), Gain, Treble, Middle and Bass on a 0-10 dial, and a tip, plus the guitar side: the pickup switch (Rhythm/neck, Middle/both, Treble/bridge) and Tone, with the guitar's volume on 10. Change edits it, saved with the song (`amp.json`). Volume is left out: it depends on the room.
- **Volume:** one Volume slider, and every source plays at the same level: the full song, the band without guitar, the guitar only (6 to 10 dB under its song when split) and Tab playback (measured from 60 s of the tab rendered with the soundfont; it came out 12 dB under a full recording). The tracks' loudness is measured once when a song is split (`levels.json`); quiet tracks are turned up through Web Audio, with a limiter so the loud strums of a sparse guitar part don't clip.
- **Chord detection:** [Chordino](https://www.isophonics.net/nnls-chroma) (through [chord-extractor](https://github.com/ohollo/chord-extractor)) listens to the recording; while it plays, the page shows the current chord big, the next one, and their shapes, as plain major/minor chords (Cmaj7 shows as C: on one song that took agreement with the Ultimate Guitar sheet from 37% to 83%). Works at any playback speed.
- **The sheet follows the track:** the line being played is highlighted and scrolled to. Sung lines are timed from [LRCLIB](https://lrclib.net) synced lyrics (looked up once by song title and length, saved as `lyrics.lrc`; only the title leaves the machine); the lines between, and songs without synced lyrics, are timed by aligning the sheet's chords to the detected ones (any capo). Click a chord (or a word) to jump the track there; the rail shows that chord big. Behind? Press `S` as the next line starts to pin it. Ahead? `W` pins the line before the lit one to now, one line back per press. Clear taps undoes them. Scroll by hand (wheel, scrollbar, arrow keys, Page Up/Down) and the sheet stays where you put it; Follow (`F`) or Play brings it back. Measured on five songs: chords alone put 51% of lines within 5 s of when they're sung; with lyrics, 94% even with half the lyric lines held back.
- **Play a line:** the bar above a followed sheet names the lit line (click a chord to pick one), its start and end and its chords. ▶ Line chords (`Q`) strums the line's chords alone, in order, on their times, at the playback speed and shifted up by the sheet's capo. ▶ Line (`A`) plays the line on the picked track alone, from its start to its end; it sets the loop to the line, so Loop (`L`), the speed trainer and count-in work on it. Start `{` `}` and End `<` `>` move the line's start or end by 0.1 s (start pins its first chord like `S`; end is saved per line, so a line before a solo stops where it should).
- **Practice tools:** speed trainer (each pass of a loop 5% faster up to full speed, U), count-in (four clicks before playing and before each loop restart, I), one-minute chord changes (pick two chords, count changes with Space or a pedal, best score kept per pair, `D`).
- **Metronome and practice log:** minutes per day against a 15-minute goal, a streak, the last 14 days, and minutes per song. Favorite a song (V, or its star on the song list) to list it first; Favorites only (F) hides the rest.

- **What's new (`X`):** the What's new button on the home, song and Learn screens shows the version from the newest entry of `web/releases.md`; clicking it lists every release, newest first. Every change adds an entry at the top of that file (`## x.y.z · date · title`, then Features, Bug fixes and Under the hood as needed); `nix flake check` verifies the order and format.

## Use it from a NixOS flake

```nix
inputs.guitar-practice.url = "github:anup98/guitar-practice";

# in the system's modules:
guitar-practice.nixosModules.default
{
  services.guitar-practice = {
    enable = true;
    dataDir = "/srv/guitar";
    user = "guitar";             # owns the song files; the splitter runs as this user
    group = "guitar";
    openFirewallOn = [ "eth0" ];   # optional: reach it from other devices on the LAN
    musicDir = "/srv/music";     # optional: offer songs from this music library as backing tracks
  };
}
```

Then open `http://localhost:8070`. Docker must be enabled (`virtualisation.docker.enable`) for the splitter.

## How it fits together

| Part | What it does |
|---|---|
| nginx (`:8070`) | serves `web/index.html` and pinned npm libraries (alphaTab, ChordSheetJS, chords-db, Atkinson Hyperlegible), and `dataDir` as `/library/`. The page lists songs from nginx's JSON directory listings and saves with WebDAV PUT, allowed only into `songs/`, `inbox/` and on `practice.json`. Nothing can be deleted through the page. With `musicDir` set, it is served read-only at `/music/`. |
| `guitar-import` (`127.0.0.1:8071`, behind `/import`, `/versions`, `/lyrics` and `/music-search`) | `import_server.py`: fetches a chords page from a fixed list of sites and returns the sheet (the page converts chords over words to ChordPro, `toChordPro` in `web/index.html`); searches `musicDir` for audio files by name. |
| `guitar-stems.path` + `guitar-stems.service` | `stems.sh`: audio landing in `inbox/` is decoded with ffmpeg, split by Demucs (`htdemucs_6s`, CPU; when its guitar part is more than 24 dB under the song, as with Riptide's ukulele, the "other" part is used as the guitar part and `split.json` says so) and its chords detected by `chords.py`, both in `python:3.11` (half the cores) from venvs pinned by `demucs-requirements.txt` and `chords-requirements.txt` (neither tool is in nixpkgs). Success: `songs/<name>/original.<ext>`, `no_guitar.mp3`, `guitar.mp3`, `split.json`, `levels.json`, `chords.json`. Failure: the file moves to `failed/` with a `.log`. |

A song is a folder in `songs/`: `sheet.cho` (your own ChordPro sheet) and other versions `sheet-<source>-<id>.cho`, `tab.<ext>` (your own tab) and other versions `tab-<source>-<id>.<ext>`, `versions.json` (`{"artist", "sheets": [{"file", "source", "url", "type", "part", "version", "rating", "votes"}], "tabs": [{"file", "source", "url", "note"}], "sheet": the picked sheet file or "detected", "tab": the picked tab file}`), the audio files, `bookmarks.json` (the riffs, `[{"t", "name"}]`) and `chords.json` (`[{"t": seconds, "chord": "Am"}]`, `"N"` = no chord), `split.json` (`{"guitarPart": "guitar" | "other"}`), `amp.json` (`{"drive", "gain", "treble", "middle", "bass", "pickup": "neck" | "both" | "bridge", "tone", "note"}`), `levels.json` (each track's mean loudness in dB: `{"original", "no_guitar.mp3", "guitar.mp3"}`), `lyrics.lrc` (synced lyrics; empty when none matched) `sync.json` (per sheet file: `{file: {"count": chords on the sheet, "taps": {chord index: seconds}, "ends": {a line's first chord index: seconds}}}`) and `tabsync.json` (per tab file: `{file: {"bars": bars played in the tab, "taps": {played bar index: seconds}}}`). `practice.json` holds seconds practiced per day and per song, chord-change scores per chord pair, the favorite songs and the chords ticked as learned. There is no login: anyone who can reach the port can add songs.

## Develop

```
nix flake check
```

runs the import server tests (chord sites and music search), the release notes format test, the chord-sheet normalizer tests against the real ChordSheetJS bundle, and shellcheck on `stems.sh`. The tests use made-up lyrics shaped like the real sites' pages.

Adding a site to the importer: a parser function in `import_server.py`, an entry in `SITES`, and a test page in `tests/test_import_server.py`.
