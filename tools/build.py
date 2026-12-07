#!/usr/bin/env python3
"""
Build the per-subject HTML files for the Mock CBT and refresh the registry in index.html.

Usage (from the project folder):
    python3 tools/build.py                      # reads question_bank.json
    python3 tools/build.py path/to/bank.json

Input: a JSON list of questions, each with
    id, subject, topic, question, options {A,B,C,D}, answer ("A".."D"),
    source_file, source_ref, outside_source (optional)

Output:
    subjects/<slug>.html   one file per subject
    index.html             the block between /*SUBJECTS:START*/ and /*SUBJECTS:END*/ is rewritten

To rename a file or give a new subject a friendly filename, add it to SLUGS below
(otherwise a filename is made from the subject name).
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
}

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

    (ROOT / "subjects").mkdir(exist_ok=True)
    registry = []
    for name, s in subjects.items():
        slug = SLUGS.get(s["prefix"]) or slugify(name)
        topics = [{"name": t, "questions": qs} for t, qs in s["topics"].items()]
        nq = sum(len(t["questions"]) for t in topics)
        payload = {"id": slug, "name": name, "topics": topics}
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        (ROOT / "subjects" / f"{slug}.html").write_text(
            PAGE.format(title=html.escape(name), nq=nq, nt=len(topics), data=data), encoding="utf-8")
        registry.append({"id": slug, "name": name, "file": f"subjects/{slug}.html", "topics": len(topics), "questions": nq})
        print(f"{slug + '.html':45} {nq:4} questions  {len(topics):3} topics")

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
        h = hashlib.sha256()
        for f in files:
            if f != "./":
                h.update((ROOT / f).read_bytes())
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
