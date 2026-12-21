# StudyBuddy

**A pixel-art study workspace for Cosmo Hacks 2026.** Cosmo helps students turn scattered notes, deadlines and university information into focused study sessions.

<img src="docs/screenshots/01-cosmo-overview.png" width="720" alt="StudyBuddy overview with Cosmo">

## What makes it different

- **Learn with Cosmo** — short recall sessions, optional Teach Cosmo feedback, timed duels and scheduled reviews.
- **See your progress** — topic maps, collectible chests, a daily study meter and a customizable companion.
- **Plan and organize** — exam plans, deadlines, tasks and notes, plus campus answers linked to saved sources.
- **Build study material** — create learning paths with lessons and quizzes or turn notes, PDFs and OCR photos into flashcards.

<img src="docs/screenshots/guided-study.gif" width="560" alt="A guided session revealing and rating a flashcard">

## Run locally

Requires Python 3.12 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open [127.0.0.1:5000](http://127.0.0.1:5000). No API key is required. On macOS or Linux, activate the environment with `source .venv/bin/activate`.

For richer fictional data, run `python seed_study_examples.py` before starting the app. For an isolated demo database, follow the [90-second demo guide](docs/demo-script.md).

### Docker

```sh
docker build -t studybuddy .
docker run --rm -p 5000:5000 -v studybuddy-data:/data studybuddy
```

The named volume retains the database between runs.

## Demo in 90 seconds

1. Show **Overview** and Cosmo’s recommended next action.
2. Open **Calendar** and show a study plan for an upcoming exam.
3. Start **Study now**, reveal a card, rate recall and try **Teach Cosmo**.
4. Open the **Knowledge map** and claim an available chest.
5. Use **Share my Cosmo** to preview the companion card.

The [demo guide](docs/demo-script.md) includes setup and timing. Screenshots use fictional data.

<img src="docs/screenshots/06-knowledge-map.png" width="480" alt="Knowledge map with topic progress">

## AI and data

StudyBuddy works locally with SQLite. Optional OpenAI-compatible, Gemini or Ollama providers can generate text for learning paths, cards, tutor feedback and plans. Offline modes use source excerpts, curated material or labelled fallbacks. Review generated content before studying it.

Topic illustrations are local SVG artwork. AI career introductions send selected entry descriptions to the configured model when requested. See [AI setup](docs/ai-setup.md) and the [demo guide’s AI disclosure](docs/demo-script.md#ai-disclosure) for details.

The MVP has one local workspace and no accounts or live multiplayer. Friend challenges contain up to five questions and answers in a portable link, readable by anyone with the link. Remote recipients need a reachable hosted address.

### Optional OCR and reminders

Install Tesseract with Polish and English language data for scanned PDFs and photos. Set `TESSERACT_CMD` if it is not on PATH. Calendar notifications require browser permission and work while the app is open. ICS exchange preserves dates and skips recurring events.

## Architecture

Flask serves HTML, CSS and vanilla JavaScript. SQLite stores the workspace, sources, decks and activity. PyMuPDF extracts PDF text. Campus answers rank passages from the active university; optional model responses use retrieved material.

```mermaid
flowchart LR
  UI[Browser] --> API[Flask]
  API --> DB[(SQLite)]
  API --> Search[Source ranking]
  Search --> DB
  API -. optional .-> AI[Language model]
```

## Tests

```sh
python -m unittest discover -s tests -v
node --test tests/challenge.test.cjs
python evaluate_learning.py
```

The tests cover study workflows, deadlines, source retrieval and document generation. The offline evaluation reports retrieval and source-word overlap on fixtures. These metrics do not establish factual or teaching quality.
