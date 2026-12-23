# GYANBANDHU
**Your Voice. Our Wisdom.** An AI-powered learning companion with a Windows desktop app and a public, static browser tutor.

## Current implementation
OpenRouter chat runs in a background thread and stores conversations in SQLite. The existing Settings page includes subject selection/auto-detection, response depth, exam marks, learner level, board, language, difficulty, and exam mode. Responses can be regenerated, simplified, summarized, translated, expanded with an example, or turned into practice questions.

The desktop and browser interfaces use a three-column tutor layout with searchable, date-grouped conversations and a deep navy/indigo visual theme. The browser app is a static site: each visitor uses their own OpenRouter key, calls OpenRouter directly from their browser, and keeps chat history in that browser's local storage.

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

## Run in a browser locally
The static site can be served locally with Python's standard library:

```powershell
python -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000`. In **Settings**, enter your OpenRouter API key and model. The key stays in browser memory and is sent directly to OpenRouter; it is never sent to GitHub Pages or stored in local storage. Refreshing or closing the tab clears it. Each visitor needs their own key and is billed by their OpenRouter account.

Conversation history is stored only in each visitor's browser `localStorage`. It is not uploaded to GitHub or a server. The desktop app continues to store its own history in SQLite.

## Publish with GitHub Pages
The public site is served from the repository root. In the GitHub repository, open **Settings → Pages**, select **Deploy from a branch**, choose branch `main` and folder `/(root)`, then save. GitHub Pages will publish the site at `https://varun917-oi.github.io/GyanBandhu/`. Search engines may take time to index a new site and do not guarantee placement.

## Configure AI
In the desktop app, open **Settings**, paste an OpenRouter API key, choose a model ID, and select **Save settings**. The key is masked and protected with Windows DPAPI for the current user. In the public browser app, each visitor enters their own key in **Settings**; the key is kept in memory and sent directly to OpenRouter, never to the site host. Alternatively, set `OPENROUTER_API_KEY` and optionally `OPENROUTER_MODEL` in the environment for the desktop app. `.env.example` documents these names; the app does not load `.env` files.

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
