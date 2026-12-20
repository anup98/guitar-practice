// Checks web/releases.md: newest first, no version twice, only the three section names, headings as "## x.y.z · YYYY-MM-DD · title".
// Usage: node releases.test.js <web/releases.md>
const fs = require("fs");

const lines = fs.readFileSync(process.argv[2], "utf8").split("\n");
const SECTIONS = ["Features", "Bug fixes", "Under the hood"];
const HEADING = /^## (\d+)\.(\d+)\.(\d+) · (\d{4}-\d{2}-\d{2}) · \S.*$/;

const fail = (msg) => { console.error(`FAIL: ${msg}`); process.exit(1); };
const releases = [];
for (const line of lines) {
  if (line.startsWith("## ")) {
    const m = HEADING.exec(line);
    if (!m) fail(`bad release heading: ${line}`);
    releases.push({ version: m.slice(1, 4).map(Number), date: m[4], heading: line, sections: [] });
  } else if (line.startsWith("### ")) {
    const name = line.slice(4);
    if (!SECTIONS.includes(name)) fail(`unknown section "${name}"`);
    if (!releases.length) fail(`section "${name}" before any release`);
    releases.at(-1).sections.push(name);
  }
}
if (!releases.length) fail("no releases");

const compare = (a, b) => a.reduce((d, n, i) => d || n - b[i], 0);
releases.forEach((r, i) => {
  if (new Set(r.sections).size !== r.sections.length) fail(`section twice in ${r.heading}`);
  if (!r.sections.length) fail(`no sections in ${r.heading}`);
  for (const other of releases.slice(0, i)) if (compare(other.version, r.version) === 0) fail(`version twice: ${r.heading}`);
  const prev = releases[i - 1];
  if (prev && (compare(prev.version, r.version) <= 0 || prev.date < r.date)) fail(`not newest first: ${r.heading} after ${prev.heading}`);
});
console.log(`ok: ${releases.length} release(s), newest ${releases[0].heading}`);
