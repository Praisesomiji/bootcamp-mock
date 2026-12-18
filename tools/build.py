#!/usr/bin/env python3
"""
Build the per-subject HTML files for the Mock CBT and refresh the registry in index.html.

Usage (from the project folder):
    python3 tools/build.py                      # reads question_bank.json
    python3 tools/build.py path/to/bank.json

Input: a JSON list of questions, each with
    id, subject, topic, question, options {A,B,C,D}, answer ("A".."D"),
    source_file, source_ref, outside_source, image, image_alt, high_yield,
    priority_tier (optional)

Output:
    subjects/<slug>.html   one file per subject
    index.html             the block between /*SUBJECTS:START*/ and /*SUBJECTS:END*/ is rewritten

To rename a file or give a new subject a friendly filename, add it to SLUGS below
(otherwise a filename is made from the subject name).
See ORDER / MERGE / EXCLUDE to control which source documents become subjects.
"""
import hashlib, html, json, re, sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "question_bank.json"

# ID prefix -> (subject id / file name). Keep these stable: history in browsers refers to the subject name.
SLUGS = {
    "TGRC": "tech-grc",
    "BTL": "bank-technology-landscape",
    "PM": "project-management",
    "SDLC": "sdlc-and-testing",
    "COMM": "communication-skills",
    "EI": "emotional-intelligence",
    "LAB": "lab-software-and-tools",
    "NDPR": "data-protection-ndpr-ndpa",
    "PE": "personal-effectiveness",
    "RISK": "risk-analysis-lab",
    "SQL": "sql-fundamentals",
    "NET": "networking-fundamentals",
    "PY": "python-basics-and-problem-solving",
    "CLOUD": "cloud-computing",
    "UB": "understanding-banking",
    "TMB": "technology-in-modern-banking",
    "LINUX": "linux-operating-system",
    "WIN": "windows-os-and-virtualization",
    "AG": "agile-scrum",
    "SQL2": "sql-day-2-query-practice",
    "CS1": "cybersecurity-threats-attacks-i",
    "CS2": "cybersecurity-threats-attacks-ii",
}

# Course order. Only these ID prefixes become exam subjects on the home screen (in this order).
ORDER = ["BTL", "PM", "SDLC", "PE", "COMM", "EI", "TGRC", "SQL", "NET", "PY", "CLOUD", "UB", "TMB", "LINUX", "WIN", "AG", "SQL2", "CS1", "CS2"]
# Course tags shown in the home-screen filter.
WEEKS = {
    "BTL": 1, "PM": 1, "SDLC": 1, "PE": 1, "COMM": 1, "EI": 1, "TGRC": 1,
    "SQL": 2, "NET": 2, "PY": 2, "CLOUD": 2,
    "UB": 3, "TMB": 3, "LINUX": 3, "WIN": 3, "AG": 3, "SQL2": 3, "CS1": 3, "CS2": 3,
}
# Supporting documents that belong inside a core subject: prefix -> (parent prefix, label for its topics).
# Random mocks draw evenly from the core deck and from each merged document, so a big supporting document cannot dominate.
MERGE = {"RISK": ("TGRC", "Risk Analysis"), "NDPR": ("TGRC", "Data Protection"), "ISO": ("TGRC", "ISO 27001")}
# Supporting documents that are NOT exam material (they stay in question_bank.json but get no subject file)
EXCLUDE = {"LAB"}
# Any other prefix found in the bank is added as its own subject after the ones above.

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · question bank</title>
<style>
body{{margin:0;font:16px/1.5 system-ui,sans-serif;background:#f4f6fb;color:#18202f}}
main{{max-width:640px;margin:10vh auto;padding:0 16px}}
.c{{background:#fff;border:1px solid #dde2ee;border-radius:12px;padding:20px}}
a{{color:#1d4ed8}}
@media (prefers-color-scheme:dark){{body{{background:#0f1420;color:#e8ecf5}}.c{{background:#171e2e;border-color:#2a3550}}a{{color:#5b8cff}}}}
</style>
</head>
<body>
<main><div class="c">
<h1 style="margin-top:0;font-size:20px">{title}</h1>
<p>This is a question-bank file for the Mock CBT ({nq} questions across {nt} topics). The app loads it automatically.</p>
<p><a href="../index.html">Open the Mock CBT</a></p>
</div></main>
<script type="application/json" id="cbt-data">{data}</script>
<script>
(function () {{
  var d = JSON.parse(document.getElementById("cbt-data").textContent);
  if (window.parent !== window) window.parent.postMessage({{cbt: "subject", data: d}}, "*");
}})();
</script>
</body>
</html>
"""


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "subject"


def main():
    items = json.loads(SRC.read_text(encoding="utf-8-sig"))
    subjects = OrderedDict()
    problems = []
    for it in items:
        try:
            opts = it["options"]
            letters = sorted(opts)
            ans = letters.index(it["answer"])
            q = {"id": it["id"], "q": it["question"].strip(), "o": [opts[k].strip() for k in letters], "a": ans}
            if it.get("high_yield") is True:
                q["hy"] = True
            priority_tier = it.get("priority_tier")
            if priority_tier is None and str(it.get("tier", "")).strip().casefold() == "high":
                priority_tier = 1
            if priority_tier is not None:
                q["tier"] = priority_tier
            if it.get("image"):
                image = it["image"]
                if not isinstance(image, str) or not (ROOT / image).is_file():
                    raise ValueError(f"image not found: {image}")
                q["img"] = image
                q["alt"] = it.get("image_alt", it["question"]).strip()
            src = " · ".join(x for x in (it.get("source_file", ""), it.get("source_ref", "")) if x)
            if src:
                q["s"] = src
            if it.get("outside_source"):
                q["x"] = 1
        except (KeyError, ValueError) as e:
            problems.append(f'{it.get("id", "?")}: {e!r}')
            continue
        prefix = it["id"].rsplit("-", 1)[0]
        s = subjects.setdefault(it["subject"], {"prefix": prefix, "topics": OrderedDict()})
        s["topics"].setdefault(it["topic"], []).append(q)

    by_prefix = {s["prefix"]: (name, s) for name, s in subjects.items()}
    order = [p for p in ORDER if p in by_prefix] + [p for p in by_prefix if p not in ORDER and p not in MERGE and p not in EXCLUDE]
    (ROOT / "subjects").mkdir(exist_ok=True)
    registry, keep = [], set()
    for prefix in order:
        name, s = by_prefix[prefix]
        topics = [{"name": t, "questions": qs} for t, qs in s["topics"].items()]
        for mp, (parent, label) in MERGE.items():
            if parent == prefix and mp in by_prefix:
                topics += [{"name": f"{label}: {t}", "g": label, "questions": qs} for t, qs in by_prefix[mp][1]["topics"].items()]
        slug = SLUGS.get(prefix) or slugify(name)
        nq = sum(len(t["questions"]) for t in topics)
        payload = {"id": slug, "name": name, "topics": topics}
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        (ROOT / "subjects" / f"{slug}.html").write_text(
            PAGE.format(title=html.escape(name), nq=nq, nt=len(topics), data=data), encoding="utf-8")
        keep.add(f"{slug}.html")
        registry.append({"id": slug, "name": name, "file": f"subjects/{slug}.html", "topics": len(topics), "questions": nq, "week": WEEKS.get(prefix)})
        print(f"{slug + '.html':45} {nq:4} questions  {len(topics):3} topics")
    for old in (ROOT / "subjects").glob("*.html"):      # remove files for subjects that are no longer built
        if old.name not in keep:
            old.unlink(); print(f"removed stale {old.name}")
    left = [by_prefix[p][0] for p in EXCLUDE if p in by_prefix]
    if left:
        print("left out of the exams: " + ", ".join(left))

    block = "const SUBJECTS = " + json.dumps(registry, ensure_ascii=False, indent=1) + ";"
    idx = ROOT / "index.html"
    text = idx.read_text(encoding="utf-8")
    new, n = re.subn(r"(/\*SUBJECTS:START\*/\n).*?(\n/\*SUBJECTS:END\*/)",
                     lambda m: m.group(1) + block + m.group(2), text, flags=re.S)
    if n != 1:
        sys.exit("Could not find the SUBJECTS markers in index.html")
    idx.write_text(new, encoding="utf-8")
    print(f"\n{sum(r['questions'] for r in registry)} questions, {len(registry)} subjects. index.html registry updated.")

    # Refresh the offline cache list + version in sw.js (version changes whenever any content changes)
    sw = ROOT / "sw.js"
    if sw.exists():
        files = ["./", "index.html", "manifest.webmanifest"]
        files += sorted(f"icons/{p.name}" for p in (ROOT / "icons").glob("*.png")) if (ROOT / "icons").exists() else []
        files += [r["file"] for r in registry]
        files += sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "assets" / "uml").rglob("*") if p.is_file()) if (ROOT / "assets" / "uml").exists() else []
        h = hashlib.sha256()
        for f in files:
            if f != "./":
                h.update((ROOT / f).read_bytes())
        h.update(b"sw-network-first-v2")
        sw_block = f'const VERSION = "{h.hexdigest()[:10]}";\nconst PRECACHE = {json.dumps(files, indent=1)};'
        swt = sw.read_text(encoding="utf-8")
        swn, n2 = re.subn(r"(/\*PRECACHE:START\*/\n).*?(\n/\*PRECACHE:END\*/)",
                          lambda m: m.group(1) + sw_block + m.group(2), swt, flags=re.S)
        if n2 == 1:
            sw.write_text(swn, encoding="utf-8")
            print(f"sw.js updated: {len(files)} files cached for offline use.")
    if problems:
        print(f"\nSKIPPED {len(problems)} malformed question(s):")
        print("\n".join("  " + p for p in problems))


if __name__ == "__main__":
    main()
