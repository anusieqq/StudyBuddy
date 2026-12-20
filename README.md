# StudyBuddy

Meet Cosmo, a friendly virtual classmate for the **Cosmo Hacks 2026** theme, Tech for Student & Community Life. StudyBuddy brings campus information, deadlines and study practice into one lightweight workspace.

Students often juggle scattered university pages, lecture notes and exam deadlines. Cosmo helps turn those into sourced answers, daily practice and a realistic study plan.

## Preview

Screenshots use a fictional student workspace and demo data.

| Overview with Cosmo | Campus chat with a source |
| --- | --- |
| <img src="docs/screenshots/01-cosmo-overview.png" width="480" alt="StudyBuddy overview with Cosmo and daily study hunger"> | <img src="docs/screenshots/02-campus-chat.png" width="480" alt="Campus chat answer linked to the scholarship source"> |
| Flashcard library and revealed answer | Daily exam study plan |
| <img src="docs/screenshots/03-flashcards.png" width="480" alt="Saved flashcard decks and a revealed answer"> | <img src="docs/screenshots/04-exam-plan.png" width="480" alt="Exam plan with daily topics and quizzes"> |

### Cosmo in motion

Select **Study tip** to see Cosmo carry her books and adjust the stack. This looping preview was captured from the live interface.

<img src="docs/screenshots/cosmo-study-tip.gif" width="442" alt="Animated preview of Cosmo carrying and adjusting a stack of books">

## Meet Cosmo

The interface uses a retro virtual-pet device theme with a warm plastic case, an LCD-inspired screen and original pixel art. Cosmo waves on arrival, relaxes in her room and brings out a stack of books when suggesting a study session. Use **Study tip** to try the book animation immediately. When you change tabs, Cosmo jumps to a side dock and watches your cursor. She jumps back when you return to a room view. Cosmo also celebrates when clicked and reacts to approaching deadlines. Use **Pause animations** to stop motion. The app also respects the system's reduced-motion preference.

Visit **Cosmo's room** to view progress and customize the robot and room. Study activities earn XP and unlock new forms at levels 5, 10 and 20. Clicking Cosmo triggers reactions without awarding XP. The daily study-hunger meter fills after three study activities.

The customization studio currently offers 88 free items for testing. Mix body paints, headwear, display colors, antenna signals and chest badges. Customize walls, floors, window views, shelf objects and rugs independently. Selections are saved in SQLite. Study points are still earned from reviews and duels, but customization currently requires no points.

Open **Appearance** to choose a color palette, a custom accent and a background. Device settings for night mode, sounds, volume and animations are also available there. Appearance choices are saved in SQLite, and device preferences are saved in the browser.

Short synthesized sounds accompany navigation, clicks, study suggestions and duel feedback. Browsers enable audio after the first interaction.

## What works

- **Cosmo missions** — explain a flashcard to Cosmo, revisit due cards in a memory expedition, practice difficult questions in a five-minute rescue, or try a timed boss battle. Teach Cosmo uses the configured model when available and a labelled keyword comparison offline. Mission results update the review schedule and journal. Reviewed topics fill the shelf in Cosmo's room, and milestones unlock keepsakes. Breaks never remove earned keepsakes.
- **Exam study plans** — set a calendar deadline to Exam or Quiz, then choose **Create study plan**. Enter daily available minutes, topics and difficulties. The model uses Cosmo’s duel and repetition memory to propose a dated plan. Without a model, or if generation fails, a labelled rule-based plan is saved. Today's tasks appear in Cosmo’s daily plan. Missed tasks can be rescheduled from the dashboard or calendar, preserving completed work. If time is insufficient, increase the daily minutes or move the exam date.
- **Cosmo’s daily plan and spaced repetition** — a daily checklist links reviews, duels and calendar checks. Rate each flashcard after revealing its answer. Reviews are scheduled over 1, 3, 7 and 14 days, with missed duel questions returned to the queue.
- **Student profile** — add a photo, name, optional email and bio, and multiple education programmes with degree, year, specialty and subjects. Switch the active programme in Campus chat, Campus sources or Calendar. Campus sources and their imported deadlines follow the active university. Manual deadlines remain shared. The profile is local and has no login or password.
- **Career profile sync** — student name, email and active major populate the career profile. The document builder offers education and an optional profile photo, and uses the student bio for a new introduction. Career-specific edits are preserved. Use **Use student profile details** to copy the student values again.
- **Campus chat** — add university web pages and ask questions against their indexed text. Answers include links to matching sources. When nothing matches, Cosmo says so. Sources are linked to the university in the student profile.
- **Calendar** — add, edit or remove manual deadlines and import dates found on pages. Browse by month, select a day or show all deadlines. Cosmo displays upcoming reminders in the dashboard and calendar.
- **Study studio** — create and save flashcards from pasted notes, a PDF or OCR photo, a topic or the student's major, in that order. Choose Basic, Intermediate or Advanced. Topic and general-knowledge decks are labelled as illustrative.
- **Buddy duel** — timed questions, a score and feedback. The timer pauses when you leave the tab or hide the browser page. Missed questions are saved and prioritized in later rounds.
- **NPC memory** — the dashboard remembers weak topics, deadlines and recent study activity.
- **Career studio** — maintain a library of projects, experience, certificates and achievements. Select entries separately for a CV and portfolio, add your own introduction, preview, download HTML or PDF, and print. Career data and the last generated selections are stored in SQLite. Choose a template and document language, attach project images, and download a PDF directly. Optional AI introductions use only selected entries.

Switch the interface between English and Polish using the language menu. Your choice is saved in the browser. With an API key, Cosmo can answer in the question's language. Offline search returns source excerpts, with a Polish translation for the scholarship demo.

On small screens, use **Menu** to switch sections. Browser Back and Forward also move between sections. Sources can be refreshed or removed from Campus sources. Existing databases assign previously saved non-demo sources to the university in the current profile during the first migration.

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

For a fuller fictional student history, run `python seed_study_examples.py` once. It adds notes, tasks, deadlines, an exam plan, decks, practice history, career entries, skills and a background gallery image to the current database. Existing profile details and document selections are preserved. Re-running the script makes no changes. **Cosmo training** brings missions and the timed duel together under one navigation entry.

## Optional language model

### Google Gemini

1. Create a key in [Google AI Studio](https://aistudio.google.com/apikey). Check your project's free-tier eligibility and [current pricing](https://ai.google.dev/gemini-api/docs/pricing).
2. Stop StudyBuddy and run `python configure_gemini.py`. Enter the key at the hidden prompt, then restart with `python app.py`.
3. Open **Student profile → AI connection**, select **Google Gemini**, save and test the connection.

The default model is `gemini-3.5-flash-lite`. Set `GEMINI_MODEL` in the environment or `.env` to change it. Gemini receives the questions and excerpts or study material used by AI features. Google states that free-tier content may be used to improve its products. Avoid sensitive material. Free usage has [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits).

### Local AI with Ollama

1. Install [Ollama for Windows](https://ollama.com/download/windows) and open it.
2. In PowerShell, download the local model with `ollama pull qwen3:4b`.
3. Start StudyBuddy with `python app.py`. Open **Student profile → AI connection**, select **Ollama (local)**, and save. Use **Test connection** to check it. The first response may take a while as the model loads.

Local Ollama needs no API key. The `qwen3:4b` download is about 2.5 GB. You can enter another installed model name in the same settings. The selected provider is saved in SQLite. To return to your previous API, select **Configured API**.

StudyBuddy connects to `http://127.0.0.1:11434/v1` by default. Set `OLLAMA_BASE_URL` before starting StudyBuddy if needed. When running StudyBuddy in Docker on Windows or macOS, use `OLLAMA_BASE_URL=http://host.docker.internal:11434/v1` and ensure Ollama is reachable from the container.

### Free testing with Groq

1. Create a key in the [Groq Console](https://console.groq.com/keys) on the Free plan. Free usage has [rate limits](https://console.groq.com/docs/rate-limits).
2. Stop the running server with Ctrl+C, then run `python configure_ai.py`. Paste the key into the hidden terminal prompt. The helper saves the Groq endpoint, model and key in the local `.env` file, which is excluded from Git.
3. Run `python app.py`. Open **Student profile → AI connection → Test connection**.

The test sends a short request to Groq. Normal AI features send the relevant questions, excerpts or selected study material to the provider. Keep sensitive information out of test material. The `.env` file contains the key in plain text. Keep it private. Process environment variables take precedence over `.env`.

### Other compatible providers

Set environment variables before starting the app. The example uses an OpenAI-compatible chat completions endpoint.

~~~powershell
$env:OPENAI_BASE_URL = "https://api.openai.com/v1"
$env:OPENAI_MODEL = "gpt-4o-mini"
$env:OPENAI_API_KEY = "your-key"
python app.py
~~~

`OPENAI_BASE_URL` should include the API prefix, usually `/v1`. If the provider is unavailable, the app falls back to local generation. `.env.example` lists the variables. The app reads the three AI variables from `.env` and the process environment.

## OCR and reminders

For local OCR, install Tesseract with Polish and English language data. If the executable is not on PATH, set `TESSERACT_CMD` to its full path. Set `TESSERACT_LANG` to override the default `pol+eng`. Docker includes both language packs. Enable OCR in Study studio for scanned PDFs or upload a photo.

Browser reminders are opt-in from Calendar. They run while StudyBuddy is open and require browser notification permission. They are not scheduled background notifications.

AI career introductions are optional and send selected entry descriptions to the configured model only when requested. Review generated text before use.

## Docker

~~~sh
docker build -t studybuddy .
docker run --rm -p 5000:5000 -v studybuddy-data:/data studybuddy
~~~

Open [http://localhost:5000](http://localhost:5000). The named volume retains the database between runs. Pass model variables with Docker's `-e` option if needed.

## Demo in 2–3 minutes

1. Open **Overview**. Cosmo remembers a weak sorting topic and shows three upcoming deadlines.
2. Open **Campus chat** and ask “What documents do I need for a social scholarship?” The answer is marked **demo** and links to the fictional source.
3. Open **Calendar** to show reminders and add a deadline.
4. Open **Study studio** and import `tests/fixtures/photosynthesis-lecture.pdf`. Generate a draft, edit a card and save the deck.
5. Open **Cosmo training → Missions → Cosmo Tutor**. Explain a card, omit the role of light, and show the hint and retry. Open **Timed duel** to demonstrate the score and streak.
6. Try **Study tip** to see Cosmo carry her books, then visit **Cosmo's room** to show progress and decorations.

For the weekly report, open **Cosmo training → Missions** and scroll to the knowledge map and report. The overview recommends a next action based on upcoming exams, due Tutor concepts and card reviews.

## How it works

~~~mermaid
flowchart LR
  UI[HTML, CSS, JavaScript] --> API[Flask routes]
  API --> Student[Student and calendar routes]
  API --> Campus[Campus routes]
  API --> Study[Deck generation and Cosmo Tutor]
  API --> Insights[Learning insights and reports]
  Student --> DB[(SQLite)]
  Campus --> Search[Passage ranking]
  Search --> DB
  Study --> DB
  Insights --> DB
  Campus -. optional .-> Model[Configured language model]
  Study -. optional .-> Model
~~~

**Data flow for a demo.** Upload a lecture PDF, review and edit the draft cards, then save them. In Cosmo training, explain a card in your own words. Tutor offers a hint on an incomplete explanation, records the specific concepts and schedules a review for the next day. The knowledge map and weekly report use recorded reviews and duel scores. Campus chat ranks passages from the active university and labels model, demo and offline search responses.

**Practice the technical explanation.** The browser sends form data to Flask. SQLite stores the workspace and review history. PDF text is extracted locally with PyMuPDF. The model is optional. Offline tutoring uses approximate keyword hints, so students should check them against the reference. Source ranking combines term frequency, document frequency and a small bilingual vocabulary.

**Shared study.** Export a deck as JSON and send it through your preferred channel. Import it on another workspace to edit or rate it. Group practice runs on one device with turn-taking. Group scores are stored separately from personal mastery. There are no accounts or live multiplayer sessions.

**Calendar exchange.** Import or export `.ics` from Calendar. Events are stored as dates. Recurring events are skipped, and times and time zones are not preserved.

Flask serves HTML, CSS and vanilla JavaScript. SQLite stores the profile, source text, deadlines, decks and activity. Optional model responses use the retrieved excerpts.

The importer reads public HTML pages and extracts dates written as `YYYY-MM-DD`. Pages requiring sign-in or JavaScript rendering may need manual dates. PDF extraction works with selectable text. Optional OCR supports photos and scanned PDF pages when Tesseract is installed. Offline topic cards cover a small curated set of subjects. Other topics produce labelled study prompts until a model is configured.

This MVP is a single local workspace. It has no accounts, email integration or social profiles. The Flask server is intended for local demonstrations.

## Tests

~~~sh
python -m unittest discover -s tests -v
python evaluate_learning.py
~~~

Tests use temporary databases and mocked page downloads and OCR. They cover the dashboard, source-grounded chat, university changes and migration, deadlines, deck origins, duel memory and retry, date extraction, career documents and PDF export.

The workflow tests also import a real generated PDF, edit and save its cards, and complete their reviews. The offline evaluation reports top-one retrieval and abstention on the bilingual fixture in `tests/fixtures/search_cases.json`. It also reports card uniqueness and source-word overlap for biology, databases and Polish material. These mechanical measurements do not establish factual or pedagogical quality. Review generated cards manually.

## Project layout

~~~text
app.py              Application setup, shared state and SQLite migrations
student_routes.py   Student profile and education
campus_routes.py    Campus sources and grounded chat
source_search.py    Bilingual passage ranking
calendar_routes.py  Event editing
calendar_exchange.py  ICS import and export
deck_generation.py  PDF, OCR and flashcard generation
deck_tools.py       Drafts, sharing, ratings and group practice
companion.py        Missions and review scheduling
tutor.py            Concept hints and difficulty memory
learning_insights.py  Mastery map and weekly report
career.py           Career library and document generation
templates/          HTML views and Cosmo illustration
static/             Responsive styles and browser interactions
tests/              Automated tests
Dockerfile          Container build
~~~
