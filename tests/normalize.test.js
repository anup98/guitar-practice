// Checks the page's chord-sheet normalizer (isChordPro, toChordPro in web/index.html) with the real ChordSheetJS bundle,
// and the simplification of detected chords (simplifyChord, simplifyChanges).
// Usage: node normalize.test.js <web/index.html> <chordsheetjs bundle.min.js>
const fs = require("fs");
const vm = require("vm");

const [page, bundle] = process.argv.slice(2);
const html = fs.readFileSync(page, "utf8");
const pick = (name) => {
  const m = new RegExp(`^function ${name}\\b[\\s\\S]*?^}$`, "m").exec(html);
  if (!m) throw new Error(`${name} not found in ${page}`);
  return m[0];
};
const ctx = {};
vm.createContext(ctx);
const FNS = ["isChordPro", "toChordPro", "simplifyChord", "simplifyChanges", "chordCode", "alignSheet", "applyTaps", "lyricWords", "parseLrc", "lyricPins", "tabChroma", "chordChroma", "warpFrames", "alignTab"];
vm.runInContext(`${fs.readFileSync(bundle, "utf8")};\n${/^const NOTE_INDEX.*$/m.exec(html)[0]}\n${FNS.map(pick).join("\n")}
globalThis.api = { ChordSheetJS, ${FNS.join(", ")} };`, ctx);
const { ChordSheetJS, isChordPro, toChordPro, simplifyChord, simplifyChanges, alignSheet, applyTaps, parseLrc, lyricPins, alignTab } = ctx.api;

const assert = (cond, msg) => { if (!cond) { console.error(`FAIL: ${msg}`); process.exit(1); } };
const chordsOf = (pro) => {
  const set = new Set();
  for (const line of new ChordSheetJS.ChordProParser().parse(pro).lines) for (const item of line.items) if (item.chords) set.add(item.chords);
  return set;
};

// Shaped like an Ultimate Guitar sheet after the import server strips [ch]/[tab]: a riff in ASCII tab under its chord
// names, section headers in brackets, an instrumental line with a repeat count.
const ug = [
  "Riff:",
  "   Cadd9            Em",
  "e|-----------------|----------------|",
  "B|-----------------|----------------|",
  "G|------4--------4-|--------0-------|",
  "D|---5-----5-------|----2-------2---|",
  "A|-3-----------3---|----------------|",
  "E|-----------------|--0---0---0---0-|",
  "",
  "[Intro]",
  "C   Am   Em   G  x2",
  "",
  "[Verse 1]",
  "C          Am",
  "Walking to the corner",
  "Em              G",
  "Counting all the lights",
  "",
  "[Chorus]",
  "F            C",
  "Sing it once again",
].join("\n");

const pro = toChordPro(ug);
const chords = chordsOf(pro);
assert(!chords.has("Intro") && !chords.has("Verse 1") && !chords.has("Chorus"), `section headers became chords: ${[...chords]}`);
assert(![...chords].some((c) => /[|-]/.test(c)), `tab lines became chords: ${[...chords]}`);
assert(!chords.has("x") && !chords.has("2") && !chords.has("x2"), `repeat count became chords: ${[...chords]}`);
assert(["C", "Am", "Em", "G", "F"].every((c) => chords.has(c)), `lost chords: ${[...chords]}`);
assert(pro.includes("{start_of_tab}\n   Cadd9            Em\ne|---"), "tab block or its chord names lost");
assert(pro.includes("{comment: Verse 1}") && pro.includes("{comment: x2}"), "section or repeat comment missing");
assert(pro.includes("[C]Walking to [Am]the corner"), `chords not placed over lyrics:\n${pro}`);
// The count written after the x, and a note after it.
const after = toChordPro("A  D  E  D  2x\n\nA  D  E  D  3x (G A G)\nWild thing");
const afterChords = chordsOf(after);
assert(!afterChords.has("2x") && !afterChords.has("3x"), `repeat count became chords: ${[...afterChords]}`);
assert(after.includes("{comment: x2}") && after.includes("{comment: x3 (G A G)}"), `repeat comments missing:\n${after}`);
// Text tabs that don't write "e|": the string name without a bar, a bar without a name, or neither.
const loose = toChordPro("Intro\nE-----------3---|\nB---1---1-------|\n|--0---0---0----|\n----2-------2---\n\nC        G\nSmoke on the water");
assert([...chordsOf(loose)].every((c) => /^[A-G]/.test(c) && !/-/.test(c)), `tab lines became chords: ${[...chordsOf(loose)]}`);
assert(loose.includes("{start_of_tab}\nE-----------3---|\nB---1---1-------|\n|--0---0---0----|\n----2-------2---\n{end_of_tab}"), `tab block lost:\n${loose}`);
// What made saved sheets unreadable: a tab legend's backslash, a stray bracket, a chord line just above a header.
const legend = toChordPro("Em      C\nDon't want to hear about it\n[Chorus)\n7/8\\7 = slide up then down\nEm   C   B\n[Verse 2]\nEm     C\nEvery single one");
new ChordSheetJS.ChordProParser().parse(legend);
// A slide down on a tab line, a chord chart of "Name: frets", and a time like "02:58".
const chart = toChordPro("e|---9\\2---|\nB|---------|\n\nChords used:\nEm7: 020000\nA5: x.0.2.2.2.x\n02:58\nPlay it {loud}\nG      C\nHey there");
new ChordSheetJS.ChordProParser().parse(chart);
assert(chart.includes("e|---9⧵2---|") && chart.includes("Em7꞉ 020000"), `chart lines lost:\n${chart}`);
assert(toChordPro("Capo: 3\nG      C\nHey there").includes("{meta: Capo 3}"), "a Capo line should stay metadata");
assert(!/\{co\[|\{\[/.test(legend), `chord laid into a comment:\n${legend}`);
// A bare section header: "sol" is a chord name in ChordSheetJS's solfège, so "solo" became a chord.
const bare = toChordPro("G  F  C\nSmoke on the water\n\nsolo\n\nG  Bb  C\n\nVerse 2:\nG  F\nThey burned down");
assert(![...chordsOf(bare)].some((c) => /undefined|solo|Verse/i.test(c)), `bare header became a chord: ${[...chordsOf(bare)]}`);
assert(bare.includes("{comment: solo}") && bare.includes("{comment: Verse 2}"), `bare header comments missing:\n${bare}`);
// "Riff:" sits right above the tab; the block must still be its own tab paragraph, rendered verbatim.
const rendered = new ChordSheetJS.HtmlDivFormatter().format(new ChordSheetJS.ChordProParser().parse(pro));
assert(rendered.includes('<div class="paragraph tab"><div class="row"><div class="literal">   Cadd9'), `tab not rendered as its own block:\n${rendered.slice(0, 400)}`);

// The importer puts "Capo N" above a capo sheet; it must stay a visible line, not turn into a chord or a header.
const capoPro = toChordPro(`Capo 2\n\n${ug}`);
assert(capoPro.startsWith("Capo 2\n"), `capo line lost:\n${capoPro.slice(0, 80)}`);
assert([...chordsOf(capoPro)].join(" ") === [...chords].join(" "), `capo line changed the chords: ${[...chordsOf(capoPro)]}`);

// Riptide's interlude: a chord in parentheses right above a tab, which is not lifted into the tab block.
const paren = toChordPro("[Interlude]\n  (C)\ne|-------3---------|\nB|-3h5-5-------5---|\n\n[Verse]\nC      G\nWords here");
assert(paren.includes("{start_of_tab}\ne|-------3") && !/\{[^}]*\[/.test(paren), `chord laid into the tab placeholder:\n${paren}`);
new ChordSheetJS.ChordProParser().parse(paren);

const already = "{title: X}\n[G]Hello [D]there";
assert(toChordPro(already) === already, "ChordPro input was changed");
assert(isChordPro("Some words day[G]\n"), "trailing inline chord not detected as ChordPro");
assert(!isChordPro("[Chorus]\nG   D\nHello there"), "section header mistaken for ChordPro");
// Detected chords as a sheet names them: extensions dropped, minor kept, slash bass dropped, repeats merged.
const simple = ["Cmaj7", "C6", "G6", "Gmaj7", "Em7", "Am", "A7", "F#m7b5", "Bbmaj7", "D/A", "Cm6", "N"].map((c) => (c === "N" ? c : simplifyChord(c)));
assert(simple.join(" ") === "C C G G Em Am A F#m Bb D Cm N", `simplifyChord: ${simple.join(" ")}`);
const merged = simplifyChanges([{ t: 0, chord: "N" }, { t: 1, chord: "Cmaj7" }, { t: 2, chord: "C" }, { t: 3, chord: "Em7" }, { t: 4, chord: "Em" }, { t: 5, chord: "N" }]);
assert(JSON.stringify(merged) === JSON.stringify([{ t: 0, chord: "N" }, { t: 1, chord: "C" }, { t: 3, chord: "Em" }, { t: 5, chord: "N" }]), `simplifyChanges: ${JSON.stringify(merged)}`);

// Following the sheet. A recording played with capo 2 (sounds D Bm A E) against a sheet in capo shapes (C Am G D),
// two seconds a chord after a 3-second silence: each sheet chord gets the time it is played.
const sheetNames = ["C", "Am", "G", "D", "C", "Am", "G", "D"];
const recording = [{ t: 0, chord: "N" }, ...["D", "Bm", "A", "E", "D", "Bm", "A", "E"].map((chord, i) => ({ t: 3 + 2 * i, chord }))];
const times = alignSheet(sheetNames, simplifyChanges(recording));
assert(times.every((t, i) => Math.abs(t - (3 + 2 * i)) <= 0.5), `alignSheet (capo 2): ${times.join(" ")}`);
// The same chord twice in a row on the sheet (G G) shares one detected change, split evenly.
const twice = alignSheet(["C", "G", "G", "Am"], [{ t: 0, chord: "C" }, { t: 2, chord: "G" }, { t: 6, chord: "Am" }, { t: 8, chord: "N" }]);
assert(Math.abs(twice[1] - 2) <= 0.5 && Math.abs(twice[2] - 4) <= 0.5 && Math.abs(twice[3] - 6) <= 0.5, `alignSheet (G G): ${twice.join(" ")}`);
assert(alignSheet(["x2"], recording) === null, "alignSheet without sheet chords");
// Taps pin chords; the ones between keep their spacing, stretched; the ones outside move with the nearest tap.
const tapped = applyTaps([0, 10, 20, 30, 40], { 1: 12, 3: 36 });
assert(JSON.stringify(tapped) === JSON.stringify([2, 12, 24, 36, 46]), `applyTaps: ${tapped.join(" ")}`);
// Sheet lines matched in order to synced lyrics, stepping over a line the sheet leaves out.
const lrc = parseLrc("[00:10.00] Walking to the corner\n[00:14.50]\n[00:15.00] Counting all the lights\n[00:20.00] Sing it once again\n[00:25.00] Walking to the corner");
assert(lrc.length === 4 && lrc[1].t === 15, `parseLrc: ${JSON.stringify(lrc)}`);
const pins = lyricPins([{ first: 0, words: ["walking", "to", "the", "corner"] }, { first: 2, words: ["sing", "it", "once", "again"] }, { first: 4, words: ["walking", "to", "the", "corner"] }, { first: 6, words: ["oh"] }], lrc);
assert(JSON.stringify(pins) === JSON.stringify({ 0: 10, 2: 20, 4: 25 }), `lyricPins: ${JSON.stringify(pins)}`);
// A tab following a recording: 16 two-second bars of C G Am F (as notes), played 1.4x slower after a 3 s intro of
// drums. Each bar should start where the recording plays it, not where the tab's own clock says.
{
  const PCS = { C: [0, 4, 7], G: [7, 11, 2], Am: [9, 0, 4], F: [5, 9, 0] };
  const names = Array.from({ length: 16 }, (_, i) => ["C", "G", "Am", "F"][i % 4]);
  const timeline = { bars: names.map((_, i) => ({ barIndex: i, occurrence: 0, ms: i * 2000 })), notes: [], endMs: names.length * 2000 };
  names.forEach((n, i) => { for (const pc of PCS[n]) timeline.notes.push({ ms: i * 2000, dur: 2000, pc }); });
  const played = [{ t: 0, chord: "N" }, ...names.map((n, i) => ({ t: 3 + i * 2.8, chord: n }))];
  const starts = alignTab(timeline, played, 3 + names.length * 2.8);
  assert(starts.every((t, i) => Math.abs(t - (3 + i * 2.8)) <= 0.5), `alignTab: ${starts.map((t) => t.toFixed(2)).join(" ")}`);
}
console.log("normalize: OK");
