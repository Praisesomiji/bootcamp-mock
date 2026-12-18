# Putting the Mock CBT online with GitHub Pages

GitHub Pages is GitHub's free website hosting. It serves your folder as a website over https, which is what makes the "install" and "works offline" features turn on.
(If you meant GitHub Codespaces or Hugging Face Spaces: you don't need either. Pages is the simple option for this app.)

## What's in the folder

| Item | Purpose |
|---|---|
| `index.html` | The app itself |
| `subjects/` | One file per subject (questions live here) |
| `manifest.webmanifest`, `sw.js`, `icons/` | Make it installable and usable offline |
| `question_bank.json` | Your source questions |
| `tools/build.py` | Rebuilds `subjects/`, the subject list and the offline cache list from the JSON |

Keep all of these together. Don't rename `index.html`.

## 1. Create the repository

1. Sign in at github.com and click **+ → New repository**.
2. Name it, for example `mock-cbt`. Choose **Public**. (Pages on private repos needs a paid plan.)
3. Tick **Add a README file**, then **Create repository**.

## 2. Upload the files

1. Unzip `cbt-mock.zip` on your computer.
2. In your new repo click **Add file → Upload files**.
3. Open the unzipped `cbt-mock` folder and drag **everything inside it** (`index.html`, `sw.js`, `manifest.webmanifest`, the `subjects` and `icons` and `tools` folders, and the rest) into the browser. Dragging folders keeps their structure.
4. Scroll down and click **Commit changes**.

Check that `index.html` is at the top level of the repo, not inside an extra `cbt-mock` folder.

## 3. Turn on Pages

1. In the repo go to **Settings → Pages**.
2. Under **Build and deployment**, set **Source: Deploy from a branch**.
3. Choose **Branch: `main`** and **Folder: `/ (root)`**, then **Save**.
4. Wait 1 to 2 minutes and refresh. The page shows your address:
   `https://YOUR-USERNAME.github.io/mock-cbt/`

Open it. Candidates use that link.

## 4. Install it as an app

- **Android (Chrome):** open the link, then menu **⋮ → Install app** (or "Add to Home screen").
- **iPhone (Safari):** open the link, tap **Share → Add to Home Screen**.
- **Laptop (Chrome or Edge):** click the install icon at the right of the address bar.

Use the **Color theme** menu in the app header to choose **System**, **Light**, or **Dark**. Your choice is saved on that device.

After the first visit the whole app is stored on the device, so it also works with no internet. Each candidate's history stays on their own device.

To focus practice, choose **Build a test from selected topics** to combine topics from one or more courses, then take all questions from that selection or a random number. This builder follows the Home week filter; choose **All weeks** to include every course. Within a course, **Topic practice** lets you select one or more topics and take all questions or a random count from that set. History highlights topics with at least three saved attempts and below the `WEAK_TOPIC_THRESHOLD` cutoff (70% by default, configurable in `index.html`); use its button to start a test preselected with those topics. After reviewing corrections, **Retake missed questions** appears when an attempt has incorrect or unanswered questions and starts a fresh attempt containing only those questions. **Back to test setup** returns to the same selection. Refreshing the tab restores the current page and, during an exam, its answers and timer.

## 5. Adding or changing questions

1. Edit or replace `question_bank.json`. Each question needs `id`, `subject`, `topic`, `question`, `options` (A to D), `answer` and optionally `source_file`, `source_ref`, `outside_source`, `image`, `image_alt`, `high_yield`, `tier` and `priority_tier`. Set `high_yield` to `true` only for questions explicitly emphasized as quiz, knowledge-check, review, checkpoint, capstone or checklist material in the source; it is not a prediction of exam content. `priority_tier` records a separate curated priority label, and a source `tier` of `High` maps to Tier 1 when no explicit `priority_tier` is set. Tier 1 questions join high-yield practice without being labeled source-emphasized; Tier 2 questions appear in a separate review mode capped at 10 questions, with questions from weak topics selected first when history shows at least 3 saved attempts below `WEAK_TOPIC_THRESHOLD`. Other source tier labels are retained in the question bank but are not automatically treated as high-yield. Learners can also mark questions for their own high-yield practice, saved only in that browser. Image paths are relative to the repository root; add the image files under `assets/` and include the note in the question if an illustration is not from its cited source.
2. Install Python 3 if you don't have it, open a terminal in the project folder and run:
   `python3 tools/build.py`
3. Upload the changed files to GitHub (**Add file → Upload files**, overwrite when asked). At minimum: `index.html`, `sw.js`, `question_bank.json` and the `subjects` folder; include any new image assets under `assets/`.
4. Candidates get the update the next time they open the app. They may need to open it twice, because the app shows the saved copy first and refreshes it in the background.

Which source documents become exam subjects is set at the top of `tools/build.py`:

- `ORDER`: the core subjects, in the order shown on the home screen (by ID prefix, e.g. `PM`).
- `WEEKS`: the course week shown in the Home filter. Week 3 currently includes Understanding Banking, Technology in Modern Banking, Linux Operating System, Windows OS and Virtualization, Agile / Scrum, SQL Day 2, Cybersecurity Threats & Attacks I and Cybersecurity Threats & Attacks II.
- `MERGE`: supporting documents that fold into a core subject as extra topics (Risk Analysis, Data Protection and ISO 27001 go into Technology GRC). Random mocks draw evenly from the core deck and from each merged document, so a large supporting document can't dominate.
- `EXCLUDE`: documents that stay in the bank but are not exams (Lab Software and Tools Setup).

A brand-new prefix in the bank (e.g. `NET-001`) appears automatically as its own subject after the core ones. To give it a friendly filename, add it to `SLUGS`; set its course week in `WEEKS` to include it in the Week filter.

## Troubleshooting

- **404 page:** Pages is still starting up (wait a few minutes), or `index.html` is nested in a subfolder.
- **"Could not load subject":** the `subjects` folder wasn't uploaded, or its structure was flattened.
- **Old version still showing:** close and reopen the app, or hard-refresh (Ctrl+Shift+R).
- **No install option:** use the https link, not a file opened from your computer. Opening `index.html` directly still works as a normal app, just without install and offline.

## Good to know

- The correct answers sit in the subject files, so a technical candidate can read them. That's fine for practice mocks, but not for anything graded.
- A public repo means anyone with the link can see the question bank.
- Browser history is per device and browser. Clearing site data erases it.
