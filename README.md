# GYANBANDHU
**Your Voice. Our Wisdom.** An AI-powered learning companion with Windows desktop and browser-based interfaces.

## Current implementation
OpenRouter chat runs in a background thread and stores conversations in SQLite. The existing Settings page includes subject selection/auto-detection, response depth, exam marks, learner level, board, language, difficulty, and exam mode. Responses can be regenerated, simplified, summarized, translated, expanded with an example, or turned into practice questions.

The desktop and browser interfaces use a three-column tutor layout with searchable, date-grouped conversations and a deep navy/indigo visual theme. The browser version runs locally at `http://127.0.0.1:5000`.

Markdown rendering supports headings, lists, tables, quotes, fenced code with syntax highlighting, and a safe HTML allowlist. Common inline and display math delimiters are converted to readable Unicode notation. The local SymPy checker validates standalone numeric equalities and asks the model to correct detected mistakes once; symbolic and LaTeX equations are deliberately not reported as independently verified.

Full MathJax/LaTeX typesetting is not bundled: Qt WebEngine is not part of the current Essentials-only installation. Voice, learning, quiz, and desktop-assistant sections remain planned for later stages.

## Run on Windows
Requires Python 3.11+.

```powershell
cd GYANBANDHU
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Run in a browser
Install the requirements above, then start the browser interface:

```powershell
python web_app.py
```

Open `http://127.0.0.1:5000`. In **Settings**, enter your OpenRouter API key and model. The key stays in that browser tab's memory and is sent only with its chat requests; it is not stored by the web app. Refreshing or closing the tab clears it. Each visitor needs their own key and is billed by their OpenRouter account. The web app does not read `.env` files.

The local server listens only on `127.0.0.1` by default. Before listening on a non-local address or deploying it, set `HOST=0.0.0.0` and a strong, unique `GYANBANDHU_WEB_SECRET`; use a hosting service that provides HTTPS. `GYANBANDHU_WEB_PASSWORD` can optionally restrict access with HTTP Basic authentication. Never put credentials in the source code or a public repository. Cloud hosting requires a hosting account and a deployment from your GitHub repository; no public URL is created by running the local server.

Web conversation history is isolated per browser session and stored in the configured `GYANBANDHU_DATA_DIR` or the user's application data directory. Cloud hosts may use ephemeral storage, so configure persistent storage if history must survive redeploys.

### Deploy to Render
After pushing the project to a GitHub repository, create a Render web service from that repository and use the included `render.yaml` Blueprint. Set `GYANBANDHU_WEB_SECRET` in Render's environment settings; do not add it to the repository. Visitors enter their own OpenRouter keys in their browser tabs. Render provides the HTTPS URL after deployment. The local URL above is only available on the computer running the app.

## Configure AI
Open **Settings**, paste an OpenRouter API key, choose a model ID, and select **Save settings**. Then use **Test connection** to make a real request and verify access. The key is masked in the UI and protected with Windows DPAPI for the current user before it is saved in application settings. Alternatively, set `OPENROUTER_API_KEY` and optionally `OPENROUTER_MODEL` in the environment before launching. `.env.example` documents the names; the app does not load `.env` files.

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
