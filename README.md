# StudyBuddy

## The problem

Students juggle scattered university pages, lecture notes and exam deadlines. Finding reliable answers and deciding what to study next takes time away from learning.

## Meet Cosmo

StudyBuddy brings campus information, deadlines and study practice into one workspace for **Cosmo Hacks 2026**. Cosmo is a virtual classmate who helps students find sources, plan revision and practise what they have learned.

## What works

- **Learning paths** — generate a visual topic tree from a subject, links or pasted notes. Read each lesson, take its quiz and track completion. Export the material as flashcards. Source-based offline paths use excerpts and generated completion questions.
- **Guided study** — **Study now** opens a short session with recall ratings and an optional Teach Cosmo step. **Study together** supports two people taking turns on one device. The knowledge map tracks review progress and offers one-time chests.
- **Daily recommendations** — the overview highlights a suggested action and a daily mission. The weekly summary counts reviews over the last seven days. **Share my Cosmo** exports a PNG of the current companion.
- **Friend challenges** — a saved deck can create a portable link with up to five questions and answers. Recipients self-rate recall and can copy their result. Anyone with the link can read its contents. Remote access requires a hosted StudyBuddy address.
- **Cosmo missions** — explain a flashcard to Cosmo, revisit due cards in a memory expedition, practice difficult questions in a five-minute rescue, or try a timed boss battle. Teach Cosmo uses the configured model when available and a labelled keyword comparison offline. Mission results update the review schedule and journal. Reviewed topics fill the shelf in Cosmo's room, and milestones unlock keepsakes. Breaks never remove earned keepsakes.
- **Exam study plans** — set a calendar deadline to Exam or Quiz, then choose **Create study plan**. Enter daily available minutes, topics and difficulties. The model uses Cosmo’s duel and repetition memory to propose a dated plan. Without a model, or if generation fails, a labelled rule-based plan is saved. Today's tasks appear in Cosmo’s daily plan. Missed tasks can be rescheduled from the dashboard or calendar, preserving completed work. If time is insufficient, increase the daily minutes or move the exam date.
- **Cosmo’s daily plan and spaced repetition** — a daily checklist links reviews, duels and calendar checks. Rate each flashcard after revealing its answer. Reviews are scheduled over 1, 3, 7 and 14 days, with missed duel questions returned to the queue.
- **Student profile** — add a photo, name, optional email and bio, and multiple education programmes with degree, year, specialty and subjects. Switch the active programme in Campus chat, Campus sources or Calendar. Campus sources and their imported deadlines follow the active university. Manual deadlines remain shared. The profile is local and has no login or password.
- **Career profile sync** — student name, email and active major populate the career profile. The document builder offers education and an optional profile photo, and uses the student bio for a new introduction. Career-specific edits are preserved. Use **Use student profile details** to copy the student values again.
- **Campus chat** — add university pages and ask questions against their indexed text. Answers link to matching sources. With no added pages, Cosmo can search the web using the university and programme, with a warning to verify the results.
- **Calendar** — add, edit or remove manual deadlines and import dates found on pages. Browse by month, select a day or show all deadlines. Cosmo displays upcoming reminders in the dashboard and calendar.
- **Study studio** — create and save flashcards from pasted notes, a PDF or OCR photo, a topic or the student's major, in that order. Choose Basic, Intermediate or Advanced. Topic and general-knowledge decks are labelled as illustrative.
- **Buddy duel** — timed questions, a score and feedback. The timer pauses when you leave the tab or hide the browser page. Missed questions are saved and prioritized in later rounds.
- **Cosmo's memory** — the dashboard remembers weak topics, deadlines and recent study activity. A daily hunger meter fills across three study activities, and learning earns XP.
- **Career studio** — maintain a library of projects, experience, certificates and achievements. Select entries separately for a CV and portfolio, add your own introduction, preview, download HTML or PDF, and print. Career data and the last generated selections are stored in SQLite. Choose a template and document language, attach project images, and download a PDF directly. Optional AI introductions use only selected entries.

## Appearance

StudyBuddy uses a retro pixel-art interface. Cosmo waves, carries books and reacts to study progress. Colors, backgrounds, sounds and animations can be adjusted in **Appearance**.

## Preview

Screenshots use a fictional student workspace and demo data.

| Overview with Cosmo | Campus chat with a source |
| --- | --- |
| <img src="docs/screenshots/01-cosmo-overview.png" width="480" alt="StudyBuddy overview with Cosmo and daily study hunger"> | <img src="docs/screenshots/02-campus-chat.png" width="480" alt="Campus chat answer linked to the scholarship source"> |
| Flashcard library and revealed answer | Daily exam study plan |
| <img src="docs/screenshots/03-flashcards.png" width="480" alt="Saved flashcard decks and a revealed answer"> | <img src="docs/screenshots/04-exam-plan.png" width="480" alt="Exam plan with daily topics and quizzes"> |

### Cosmo in motion

This staged preview shows Cosmo waving, celebrating, scratching her head, looking around, stretching, dozing, carrying books and driving. Speech bubbles are hidden in the recording.

<img src="docs/screenshots/cosmo-study-tip.gif" width="442" alt="Animated preview of Cosmo's reactions and idle movements">

### Daily study hunger

Each completed study activity fills one segment, up to three per day. Cosmo's expression changes as the meter fills and hearts appear when it is full. This preview stages the four daily levels in the interface.

<img src="docs/screenshots/cosmo-study-hunger.gif" width="457" alt="Cosmo changes from a sad expression to a delighted expression as the daily study meter fills">

### Guided study walkthrough

The preview shows a recall card, its revealed answer and the self-rating step.

<img src="docs/screenshots/guided-study.gif" width="720" alt="Guided study session revealing a flashcard and rating recall">

### More study views

| Guided study | Knowledge map |
| --- | --- |
| <img src="docs/screenshots/05-guided-study.png" width="480" alt="Guided recall question"> | <img src="docs/screenshots/06-knowledge-map.png" width="480" alt="Knowledge map with topic progress and chests"> |

<img src="docs/screenshots/07-learning-paths.png" width="640" alt="Study studio learning paths and suggested topics">

## Language and workspace

Switch the interface between English and Polish using the language menu. Your choice is saved in the browser. With an API key, Cosmo can answer in the question's language. Offline search returns source excerpts, with a Polish translation for the scholarship demo.

On small screens, use **Menu** to switch sections. Browser Back and Forward also move between sections. Sources can be refreshed or removed from Campus sources. Existing databases assign previously saved non-demo sources to the university in the current profile during the first migration.

## Run locally

With Python 3.12 or newer

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
~~~

Open [localhost:5000](http://127.0.0.1:5000). No API key is required. On macOS or Linux, activate with `source .venv/bin/activate`.

For richer demo data, run `python seed_study_examples.py` before starting the app.

## Optional AI

The demo works without a key. Configure an OpenAI-compatible provider, Gemini or local Ollama for model-generated responses. See [AI setup](docs/ai-setup.md).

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

For a shorter walkthrough, see the [90-second demo guide](docs/demo-script.md).

1. Open **Overview**. Cosmo remembers a weak sorting topic and shows three upcoming deadlines.
2. Open **Campus chat** and ask “What documents do I need for a social scholarship?” The answer is marked **demo** and links to the fictional source.
3. Open **Calendar** to show reminders and add a deadline.
4. Open **Study studio** and import `tests/fixtures/photosynthesis-lecture.pdf`. Generate a draft, edit a card and save the deck.
5. Open **Cosmo training → Cosmo Tutor**. Explain a card, omit the role of light, and show the hint and retry. Open **Timed duel** to demonstrate the score and streak.
6. Try **Study tip** to see Cosmo carry her books, then visit **Cosmo's room** to show progress and decorations.

For the weekly report, scroll to the report in **Cosmo training**. The overview recommends a next action based on upcoming exams and study history.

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
app.py              Flask application factory and module registration
database.py         SQLite schema, migrations and demo initialization
workspace_state.py  Dashboard response aggregation
ai_provider.py      Model adapters and AI settings
cosmo_routes.py     Cosmo progress and customization
cosmetic_catalog.py Cosmo customization catalogue
appearance_routes.py Appearance preferences and background images
study_routes.py    Reviews, daily tasks and duels
student_data.py    Student state and active programme
campus_content.py  Campus page text and event extraction
demo_data.py       Fictional campus pages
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
