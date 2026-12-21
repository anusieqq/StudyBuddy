# StudyBuddy

## The problem

Students often keep lecture notes, exam dates, assignments and university information in different places. Finding the right material and deciding what to revise can take time away from learning. A list of notes alone also gives little feedback on what a student remembers.

## Our solution

StudyBuddy brings planning and practice into one workspace. Cosmo, a pixel-art companion, suggests a next step based on deadlines and study activity. Students can turn their notes into lessons or flashcards, practise recall and see their progress on a knowledge map.

<img src="docs/screenshots/01-cosmo-overview.png" width="720" alt="StudyBuddy overview with Cosmo">

## Features

### Cosmo and the overview

The overview shows a recommended action, today's mission and upcoming deadlines. Cosmo reacts to completed study activities through a daily study meter, animations and level changes. Students can customize the companion and its room, then export a companion card as a PNG.

<img src="docs/screenshots/cosmo-study-hunger.gif" width="420" alt="Cosmo's expressions as the daily study meter fills">

### Guided study and flashcards

Students can create cards from pasted notes, a PDF, a photo with OCR, or a topic. **Study now** opens a short session where students reveal each answer and rate their recall. Scheduled reviews return cards after 1, 3, 7 and 14 days. Students can also explain a concept to Cosmo and receive a hint when the explanation needs work.

<img src="docs/screenshots/guided-study.gif" width="560" alt="A guided session revealing and rating a flashcard">

<img src="docs/screenshots/03-flashcards.png" width="720" alt="Saved flashcards and review controls">

<img src="docs/screenshots/17-study-reviews.png" width="720" alt="Scheduled review controls">

**Cosmo reviewing cards**

<img src="docs/screenshots/cosmo-17-study-reviews.gif" width="190" alt="Happy Cosmo reviewing a card">

<img src="docs/screenshots/18-create-flashcards.png" width="720" alt="Flashcard generation from notes and PDFs">

**Cosmo making flashcards**

<img src="docs/screenshots/cosmo-18-create-flashcards.gif" width="190" alt="Happy Cosmo making flashcards">

### Learning paths

A learning path organizes a topic into lessons and quizzes. Students can use notes or public source links as material, follow the lesson tree and track completion. Quiz questions can also become flashcards for later review. The interface labels source-based and demo outlines when no model is used.

<img src="docs/screenshots/07-learning-paths.png" width="720" alt="A learning path and its lesson">

**Cosmo reading a book**

<img src="docs/screenshots/cosmo-07-learning-paths.gif" width="190" alt="Happy Cosmo reading during study">

### Cosmo training and knowledge map

Training includes a timed duel, a memory expedition and practice for difficult cards. The knowledge map shows review progress by topic and offers chests at milestones. A weekly report summarizes recorded reviews and duel results.

<img src="docs/screenshots/06-knowledge-map.png" width="480" alt="Knowledge map with topic progress">

<img src="docs/screenshots/08-cosmo-training.png" width="720" alt="Cosmo training missions">

**Cosmo lifting a barbell**

<img src="docs/screenshots/cosmo-08-cosmo-training.gif" width="190" alt="Happy Cosmo lifting a barbell">

<img src="docs/screenshots/19-timed-duel.png" width="720" alt="Timed duel deck selection">

**Cosmo watching the duel**

<img src="docs/screenshots/cosmo-19-timed-duel.gif" width="190" alt="Happy Cosmo with a stopwatch">

### Calendar, tasks and notes

The calendar stores deadlines and can import or export dates in ICS format. For an exam or quiz, students can build a dated study plan using their available time and topics. The organizer keeps personal tasks and notes in separate tabs. Notes can be turned into flashcards.

<img src="docs/screenshots/11-calendar.png" width="720" alt="Calendar with upcoming deadlines">

**Cosmo checking the calendar**

<img src="docs/screenshots/cosmo-11-calendar.gif" width="190" alt="Happy Cosmo checking calendar pages">

<img src="docs/screenshots/04-exam-plan.png" width="600" alt="Daily exam study plan">

<img src="docs/screenshots/09-tasks.png" width="720" alt="Tasks tab">

**Cosmo checking tasks**

<img src="docs/screenshots/cosmo-09-tasks.gif" width="190" alt="Happy Cosmo checking a task list">

<img src="docs/screenshots/10-notes.png" width="720" alt="Notes tab">

**Cosmo writing notes**

<img src="docs/screenshots/cosmo-10-notes.gif" width="190" alt="Happy Cosmo writing in a notebook">

### Campus chat

Students can add public university pages and ask questions about procedures, scholarships or exams. Cosmo links answers to matching passages from the active university's sources. Students can check the original material when an answer is uncertain.

<img src="docs/screenshots/02-campus-chat.png" width="720" alt="Campus chat with a source-linked answer">

**Cosmo chatting**

<img src="docs/screenshots/cosmo-02-campus-chat.gif" width="190" alt="Happy Cosmo with a chat bubble">

### Sharing and career studio

Students can share a small flashcard challenge through a portable link or practise together on one device. Career studio keeps projects, experience and certificates for CV and portfolio documents, with previews and PDF export.

<img src="docs/screenshots/15-career-studio.png" width="720" alt="Career studio profile and skills">

**Cosmo reviewing a portfolio**

<img src="docs/screenshots/cosmo-15-career-studio.gif" width="190" alt="Happy Cosmo reviewing career material">

### Cosmo's room and appearance

Students can change Cosmo's appearance, decorate the room and choose workspace colors and backgrounds. The student profile stores programmes, interests and study details.

<img src="docs/screenshots/12-cosmo-room.png" width="720" alt="Cosmo in the room">

<img src="docs/screenshots/13-room-customization.png" width="720" alt="Room customization options">

<img src="docs/screenshots/14-appearance.png" width="720" alt="Workspace appearance settings">

**Cosmo painting**

<img src="docs/screenshots/cosmo-14-appearance.gif" width="190" alt="Happy Cosmo painting at an easel">

<img src="docs/screenshots/16-student-profile.png" width="720" alt="Student profile">

**Cosmo observing the profile**

<img src="docs/screenshots/cosmo-16-student-profile.gif" width="190" alt="Happy Cosmo during profile viewing">

The screenshots use fictional demo data. The Cosmo GIFs show the special animations in the interface with a happy expression staged for the preview.

## Run locally

Requires Python 3.12 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser. On macOS or Linux, activate the environment with `source .venv/bin/activate`. To load fictional examples, run `python seed_study_examples.py` before starting the app.

### Docker

```sh
docker build -t studybuddy .
docker run --rm -p 5000:5000 -v studybuddy-data:/data studybuddy
```

The volume keeps the SQLite database between runs.

## AI and data

The app runs without an API key. An optional OpenAI-compatible provider, Gemini or local Ollama can generate text for cards, paths, tutor feedback and plans. Offline modes use source excerpts, curated material or labelled fallbacks. Review generated content before using it.

Topic illustrations are local SVG artwork. Optional AI career introductions send selected entry descriptions to the configured model when requested. The MVP uses one local workspace and has no accounts or live multiplayer. Anyone with a challenge link can read its included questions and answers.

OCR requires Tesseract with the appropriate language data. Calendar notifications require browser permission and work while the app is open. ICS import skips recurring events and stores dates without times.

## Implementation and tests

Flask serves HTML, CSS and vanilla JavaScript. SQLite stores the workspace and study history. PyMuPDF extracts PDF text.

```sh
python -m unittest discover -s tests -v
node --test tests/challenge.test.cjs
python evaluate_learning.py
```

The tests cover study workflows, deadlines, source retrieval and document generation. The offline evaluation measures retrieval and source-word overlap on fixtures. Generated learning material still needs human review.
