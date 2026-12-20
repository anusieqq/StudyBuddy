# Optional AI setup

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
