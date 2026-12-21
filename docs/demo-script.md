# Cosmo Hacks · demo in 90 seconds

Use the in-app **Demo guide** on Overview. The steps open real workspace actions.

## Preparation

For a separate fictional workspace, open a fresh PowerShell window in the project directory and run

```powershell
$env:STUDYBUDDY_DB = "$PWD\instance\hackathon-demo.sqlite"
.\.venv\Scripts\python.exe seed_study_examples.py
.\.venv\Scripts\python.exe app.py
```

Open the local address printed by Flask. This database is separate from the usual workspace. The seed contains fictional records. If an exam plan is missing, create one from a future exam in Calendar before presenting. Verify the selected language and AI provider in Settings.

## Story

1. **0–15 s** — Show the upcoming exam and explain the problem of scattered deadlines and notes.
2. **15–35 s** — Open Calendar and the exam plan. Show the daily tasks and their material source.
3. **35–60 s** — Select **Study now**. Reveal a card, rate recall and use **Teach Cosmo** to explain a concept.
4. **60–75 s** — Open the knowledge map. Show the topic island, progress and an available chest.
5. **75–90 s** — Share the Cosmo card. A saved deck also supports a portable friend challenge and local group practice.

## AI disclosure

StudyBuddy can use a configured OpenAI-compatible provider, Gemini or local Ollama for text tasks such as flashcards, learning paths, tutor feedback and study plans. Availability depends on the selected provider. The interface labels generated content and offline fallbacks where recorded. Topic illustrations are local SVG artwork. Review the actual provider settings and the submission's AI disclosure before presenting. Workshop attendance should be reported separately by the team.
