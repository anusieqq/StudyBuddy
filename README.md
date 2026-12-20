# StudyBuddy

Meet Nova, a friendly virtual classmate for the **Cosmo Hacks 2026** theme, Tech for Student & Community Life. StudyBuddy brings campus information, deadlines and study practice into one lightweight workspace.

The interface uses a retro virtual-pet device theme with a warm plastic case, an LCD-inspired screen and original pixel art. Nova waves on arrival, relaxes in her room and brings out a stack of books when suggesting a study session. Use **Study tip** to try the book animation immediately. When you change tabs, Nova jumps to a side dock and watches your cursor. She jumps back when you return to a room view. Nova also celebrates when clicked and reacts to approaching deadlines. Use **Pause animations** to stop motion. The app also respects the system's reduced-motion preference.

Visit **Nova's room** to view progress, customize the robot and room, and change night mode or optional retro sounds. Study activities earn XP and unlock new forms at levels 5, 10 and 20. Clicking Nova also earns a small amount of XP, with a five-second reward cooldown.

The customization studio currently offers 88 free items for testing. Mix body paints, headwear, display colors, antenna signals and chest badges. Customize walls, floors, window views, shelf objects and rugs independently. Selections are saved in SQLite. Study points are still earned from reviews and duels, but customization currently requires no points.

## What works

- **Student profile** — university, major, year and subjects stored in SQLite.
- **Campus chat** — add university web pages and ask questions against their indexed text. Answers include links to matching sources. When nothing matches, Nova says so.
- **Calendar** — add deadlines manually or import dates found on pages. Nova displays upcoming reminders in the dashboard and calendar.
- **Study studio** — create and save flashcards from pasted notes, a text-based PDF, a topic or the student's major, in that order. Choose Basic, Intermediate or Advanced. Topic and general-knowledge decks are labelled as illustrative.
- **Buddy duel** — timed questions, a score and feedback. Missed questions are saved and prioritized in later rounds.
- **NPC memory** — the dashboard remembers weak topics, deadlines and recent study activity.
- **Career studio** — maintain a library of projects, experience, certificates and achievements. Select entries separately for a CV and portfolio, add your own introduction, preview, download HTML or print to PDF. Career data and the last generated selections are stored in SQLite. Text generation is manual for now.

The interface is in English. With an API key, Nova can answer in the question's language. Offline search returns source excerpts, with a Polish translation for the scholarship demo.

## Run locally

Use Python 3.12 or newer.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
~~~

On macOS or Linux, activate the environment with `source .venv/bin/activate`.

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The first launch creates `instance/studybuddy.sqlite` and seeds the fictional Cosmos University workspace. No API key is required.

## Optional language model

Set environment variables before starting the app. The example uses an OpenAI-compatible chat completions endpoint.

~~~powershell
$env:OPENAI_BASE_URL = "https://api.openai.com/v1"
$env:OPENAI_MODEL = "gpt-4o-mini"
$env:OPENAI_API_KEY = "your-key"
python app.py
~~~

`OPENAI_BASE_URL` should include the API prefix, usually `/v1`. The app sends questions and matching excerpts, or study material when generating cards, to the configured provider. If the provider is unavailable, the app falls back to local generation. `.env.example` lists the variables; the app reads the process environment directly.

## Docker

~~~sh
docker build -t studybuddy .
docker run --rm -p 5000:5000 -v studybuddy-data:/data studybuddy
~~~

Open [http://localhost:5000](http://localhost:5000). The named volume retains the database between runs. Pass model variables with Docker's `-e` option if needed.

## Demo in 2–3 minutes

1. Open **Overview**. Nova remembers a weak sorting topic and shows three upcoming deadlines.
2. Open **Campus chat** and ask “What documents do I need for a social scholarship?” The answer is marked **demo** and links to the fictional source.
3. Open **Calendar** to show reminders and add a deadline.
4. Open **Study studio**, generate a deck from notes or the topic “Sorting algorithms”, and reveal a card.
5. Open **Buddy duel**, select the sorting deck, answer the timed questions and show the grade, streak and celebration. Return to Overview to see Nova's memory.
6. Try **Study tip** to see Nova carry her books, then visit **Nova's room** to show progress and decorations.

## How it works

Flask serves HTML, CSS and vanilla JavaScript. SQLite stores the profile, source text, deadlines, decks and activity. Campus search ranks passages by shared words, with a small Polish-to-English vocabulary for the demo. Optional model responses use the retrieved excerpts.

The importer reads public HTML pages and extracts dates written as `YYYY-MM-DD`. Pages requiring sign-in or JavaScript rendering may need manual dates. PDF extraction works with selectable text. **OCR for photos and scanned PDFs is a TODO.** Offline topic cards cover a small curated set of subjects. Other topics produce labelled study prompts until a model is configured.

This MVP is a single local workspace. It has no accounts, email integration, social features or multiplayer mode. The Flask server is intended for local demonstrations.

## Tests

~~~sh
python -m unittest discover -s tests -v
~~~

Tests use temporary databases and mocked page downloads. They cover the dashboard, source-grounded chat, profile, deadlines, deck origins, duel memory and date extraction.

## Project layout

~~~text
app.py              Flask routes, indexing and SQLite storage
career.py           Career library and document generation
templates/          HTML views and Nova illustration
static/             Responsive styles and browser interactions
tests/              Automated tests
Dockerfile          Container build
~~~
