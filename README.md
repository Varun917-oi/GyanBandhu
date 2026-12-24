# GYANBANDHU
**Your Voice. Our Wisdom.** An AI-powered learning companion with a Windows desktop app and a public browser tutor.

## Current implementation
OpenRouter chat runs in a background thread and stores conversations in SQLite. The existing Settings page includes subject selection/auto-detection, response depth, exam marks, learner level, board, language, difficulty, and exam mode. Responses can be regenerated, simplified, summarized, translated, expanded with an example, or turned into practice questions.

The desktop and browser interfaces use a deep navy/indigo visual theme. The public browser app uses a small server-side proxy for OpenRouter requests, so visitors do not need personal API keys. Chat history stays in each visitor's browser.

Desktop and browser answers render Markdown headings, lists, tables, quotes, fenced code with syntax highlighting, and a safe HTML allowlist. Previously saved browser answers are formatted when their conversation is reopened. Each browser answer also offers Regenerate, Simpler, Example, Summarize, Translate, and Practice follow-ups. Common inline and display math delimiters are converted to readable Unicode notation. The local SymPy checker validates standalone numeric equalities and asks the model to correct detected mistakes once; symbolic and LaTeX equations are deliberately not reported as independently verified.

The browser app now includes Study planning with day/week/month task filters, a focus timer, practice-based revision reminders, and Subjects with learner-managed chapter/topic trackers. It includes AI-generated multiple-choice, true/false, numerical, and fill-in practice with recorded results, a personal Library, browser speech recognition and speech playback where supported, and Progress summaries calculated from recorded tasks, sessions, practice results, and self-reported topic status. Each module's local activity is partitioned by Google account on that browser. Tutor supports ten selectable teaching modes. Text, Markdown, and CSV files can be used for AI summaries and revision notes. PDF and image uploads support local preview; DOCX and PPTX files can be downloaded, but document text extraction and retrieval-augmented question answering are not implemented.

The curriculum page deliberately reports that official chapter data is missing; it does not invent syllabus coverage. The browser voice page depends on browser speech features and does not provide microphone selection or wake-word detection. Learning activities do not sync between devices. Full MathJax/LaTeX typesetting is not bundled: Qt WebEngine is not part of the current Essentials-only desktop installation.

## Run on Windows
Requires Python 3.11+.

```powershell
cd GYANBANDHU
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Run the browser app locally
Install the dependencies, set `OPENROUTER_API_KEY` in the process environment, and start the web server:

```powershell
$env:OPENROUTER_API_KEY = "your_openrouter_api_key"
python web_server.py
```

Open `http://127.0.0.1:5000`. The browser sends questions to the local server; the API key is never sent to or included in the browser.

Conversation history is stored in each visitor's browser `localStorage`. Recent messages are sent to the AI service to generate replies and are not saved by the web server. The desktop app continues to store its own history in SQLite.

## Publish the browser app
The static interface is published from the repository root with GitHub Pages at `https://varun917-oi.github.io/GyanBandhu/`. The Flask API is deployed separately at `https://gyanbandhu-public-api-varun917.onrender.com` using the included `render.yaml` Blueprint. Set `OPENROUTER_API_KEY` as a private Render service environment variable; never put a real key in GitHub, browser code, or chat. The Pages app calls the Render service configured in `static/config.js`.

The shared provider key is used for all browser visitors, so requests consume your OpenRouter account quota and may incur charges. Configure a spending limit with OpenRouter. The API also limits each client IP to 8 requests per minute and caps prompt/history sizes; these limits reduce abuse but do not replace a provider-side spending cap. GitHub Pages search indexing can take time and is not guaranteed.

The browser app requires Google sign-in. Create a Google OAuth client ID for a Web application and allow `https://varun917-oi.github.io` as an authorized JavaScript origin (add your local development origin when needed). Set that client ID as the Render `GOOGLE_CLIENT_ID` environment variable. The Flask API verifies Google ID tokens before accepting chat requests. On first sign-in in a browser, learners enter their study level and learning or future goals; they can update these later in Settings. The profile and conversation history are stored in browser local storage under the verified Google account ID, so accounts on one browser stay separate; neither syncs to other devices. The profile is included with chat requests to tailor explanations and relevant study suggestions, and the server does not persist it. Existing unsigned browser history is not automatically assigned to an account.

The shared learner profile now also supports display name, class, learner-selected board/session/stream/subjects, preferred language, learning preferences, and versioned empty-by-default assessment, topic-mastery, and revision evidence. Profile data remains device-local in the browser and local in desktop settings. The curriculum catalog currently exposes Classes 6–12 and configurable board/session selections, but no official syllabus chapters are bundled; the app reports this gap and does not claim exact chapter alignment. See [Stage 1 architecture notes](docs/student-intelligence-stage1.md).

## Configure AI
In the desktop app, open **Settings**, paste an OpenRouter API key, choose a model ID, and select **Save settings**. The key is masked and protected with Windows DPAPI for the current user. For the browser app, set `OPENROUTER_API_KEY` privately in the Render service environment. `OPENROUTER_MODEL` optionally selects the shared model and defaults to `openai/gpt-4o-mini`. `.env.example` documents these names; the app does not load `.env` files.

The default model is `openai/gpt-4o-mini`; availability and provider pricing/quotas depend on OpenRouter and the selected model. No key is needed to launch the interface.

Set **Subject** to **Auto Detect**, **Answer depth** to **Standard**, and **Exam marks** to **Auto** for adaptive defaults. Optional learner preferences are included in the system instructions but do not claim exact curriculum alignment.

Conversation history is stored in `%USERPROFILE%\.gyanbandhu\conversations.sqlite3`. The local application log is `gyanbandhu.log` in the launch directory and does not include credentials.

## Stage 2 verification
Use **Settings → Test connection** to verify the live provider and API key. Then send multiple prompts, start a new conversation, and reopen entries from Conversation History to check persistence and isolated context. Provider calls require a working internet connection and a valid OpenRouter key.

## Local tests
Run the focused response-engine, rendering, and math-check tests with:

```powershell
python -m unittest discover -s tests -v
```
