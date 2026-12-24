"""Main window, chat, settings, and persistent conversation history."""
import logging
import uuid
from datetime import date, timedelta
from PySide6.QtCore import Qt, QSettings, QThread, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QScrollArea, QSpinBox,
    QDoubleSpinBox, QStackedWidget, QTextBrowser, QVBoxLayout, QWidget, QListWidget,
    QListWidgetItem)
from app.robot import RobotAvatar
from core.ai_engine import AIError, OpenRouterClient
from core.conversation_manager import ConversationManager
from core.markdown_renderer import markdown_html, markdown_stylesheet
from core.response_engine import (BOARD_OPTIONS, DEPTH_OPTIONS, DIFFICULTY_OPTIONS,
    LANGUAGE_OPTIONS, MARK_OPTIONS, SUBJECT_OPTIONS, ResponseProfile)
from core.secret_store import protect_secret, reveal_secret

logging.basicConfig(filename="gyanbandhu.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


class Worker(QThread):
    succeeded = Signal(str, object)
    failed = Signal(str, str)

    def __init__(self, task, client, history=None, prompt="", profile=None,
                 conversation_id=None, context_history=None):
        super().__init__()
        self.task, self.client, self.history, self.prompt = task, client, history or [], prompt
        self.profile = profile or ResponseProfile()
        self.conversation_id = conversation_id
        self.context_history = context_history or []

    def run(self):
        try:
            if self.task == "test":
                self.client.test_connection()
                self.succeeded.emit(self.task, True)
            else:
                self.succeeded.emit(self.task, self.client.reply(self.history, self.prompt, self.profile))
        except AIError as exc:
            self.failed.emit(self.task, str(exc))
        except Exception as exc:
            logging.exception("Unexpected background task failure")
            self.failed.emit(self.task, "An unexpected error occurred. Check the local log for details.")


class MainWindow(QMainWindow):
    PAGES = ["Dashboard", "AI Chat", "Voice Assistant", "Learning Centre",
             "Quiz Centre", "Conversation History", "Settings"]
    NAV_ORDER = ["AI Chat", "Dashboard", "Voice Assistant", "Learning Centre",
                 "Quiz Centre", "Conversation History", "Settings"]
    NAV_LABELS = {
        "Dashboard": "▦  Study",
        "AI Chat": "⌂  Tutor",
        "Voice Assistant": "◖  Voice Assistant",
        "Learning Centre": "▤  Subjects",
        "Quiz Centre": "▦  Practice",
        "Conversation History": "▣  Library",
        "Settings": "⚙  Settings",
    }

    def __init__(self):
        super().__init__()
        self.setWindowTitle("GYANBANDHU — Your Voice. Our Wisdom.")
        self.resize(1280, 800)
        self.setMinimumSize(980, 650)
        self.store = QSettings("GYANBANDHU", "Desktop")
        if not self.setting("student_id", ""):
            self.store.setValue("student_id", str(uuid.uuid4()))
        self.db = ConversationManager()
        self.conversation_id = self.db.create()
        self.worker = None
        root, outer = QWidget(), QHBoxLayout()
        root.setLayout(outer)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        sidebar = QFrame(); sidebar.setObjectName("sidebar"); sidebar.setFixedWidth(232)
        nav = QVBoxLayout(sidebar); nav.setContentsMargins(20, 24, 20, 18); nav.setSpacing(7)
        brand = QLabel("◉  GYANBANDHU"); brand.setObjectName("brand"); nav.addWidget(brand)
        tagline = QLabel("YOUR VOICE. OUR WISDOM."); tagline.setObjectName("tagline"); nav.addWidget(tagline)
        nav.addSpacing(27)
        self.chat_sidebar = self._chat_sidebar()
        self.chat_sidebar.hide()
        self.stack, self.buttons, self.status_labels = QStackedWidget(), {}, []
        for name in self.PAGES:
            if name == "Dashboard": page = self._dashboard()
            elif name == "AI Chat": page = self._chat_page()
            elif name == "Conversation History": page = self._history_page()
            elif name == "Settings": page = self._settings_page()
            else: page = self._simple_page(name)
            self.stack.addWidget(page)
        for name in self.NAV_ORDER:
            if name in ("Conversation History", "Settings"):
                separator = QFrame(); separator.setObjectName("navDivider")
                separator.setFrameShape(QFrame.Shape.HLine); nav.addWidget(separator)
                nav.addSpacing(5)
            label = self.NAV_LABELS.get(name, name)
            b = QPushButton(label); b.setObjectName("navButton"); b.setCheckable(True)
            b.clicked.connect(lambda checked=False, idx=self.PAGES.index(name): self.navigate(idx))
            nav.addWidget(b); self.buttons[name] = b
        nav.addStretch(1)
        status = QLabel("●  DESKTOP MODE\n   Hardware bridge ready for future integration")
        status.setObjectName("smallStatus"); status.setWordWrap(True); nav.addWidget(status)
        outer.addWidget(sidebar); outer.addWidget(self.chat_sidebar); outer.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.navigate(1)
        self.refresh_status()

    def _chat_sidebar(self):
        panel = QFrame(); panel.setObjectName("chatSidebar"); panel.setFixedWidth(268)
        layout = QVBoxLayout(panel); layout.setContentsMargins(12, 24, 12, 18); layout.setSpacing(12)
        title = QLabel("Tutor"); title.setObjectName("secondaryTitle"); layout.addWidget(title)
        new = QPushButton("＋  New chat"); new.setObjectName("secondaryNewChat")
        new.clicked.connect(self.new_conversation); layout.addWidget(new)
        self.chat_search = QLineEdit(); self.chat_search.setObjectName("chatSearch")
        self.chat_search.setPlaceholderText("⌕  Search chats")
        self.chat_search.textChanged.connect(self.refresh_chat_sidebar); layout.addWidget(self.chat_search)
        self.chat_conversations = QListWidget(); self.chat_conversations.setObjectName("chatList")
        self.chat_conversations.itemClicked.connect(self.open_chat_sidebar_item)
        layout.addWidget(self.chat_conversations, 1)
        self.refresh_chat_sidebar()
        return panel

    def refresh_chat_sidebar(self):
        if not hasattr(self, "chat_conversations"):
            return
        query = self.chat_search.text().strip().casefold() if hasattr(self, "chat_search") else ""
        self.chat_conversations.clear()
        today = date.today()
        groups = {"TODAY": [], "YESTERDAY": [], "LAST 7 DAYS": [], "OLDER": []}
        for conversation in self.db.list_conversations():
            title = conversation["title"]
            if query and query not in title.casefold():
                continue
            updated = date.fromisoformat(conversation["updated"][:10])
            if updated == today:
                group = "TODAY"
            elif updated == today - timedelta(days=1):
                group = "YESTERDAY"
            elif updated >= today - timedelta(days=7):
                group = "LAST 7 DAYS"
            else:
                group = "OLDER"
            groups[group].append(conversation)
        for group, conversations in groups.items():
            if not conversations:
                continue
            header = QListWidgetItem(group)
            header.setFlags(Qt.ItemFlag.NoItemFlags)
            header.setData(Qt.ItemDataRole.UserRole, None)
            self.chat_conversations.addItem(header)
            for conversation in conversations:
                item = QListWidgetItem(conversation["title"] or "New conversation")
                item.setData(Qt.ItemDataRole.UserRole, conversation["id"])
                item.setToolTip(conversation["title"])
                self.chat_conversations.addItem(item)
                if conversation["id"] == self.conversation_id:
                    self.chat_conversations.setCurrentItem(item)

    def open_chat_sidebar_item(self, item):
        conversation_id = item.data(Qt.ItemDataRole.UserRole)
        if conversation_id:
            self.conversation_id = conversation_id
            self.load_messages()
            self.navigate(1)

    def _header(self, layout, title):
        heading = QHBoxLayout(); label = QLabel(title); label.setObjectName("pageTitle"); heading.addWidget(label); heading.addStretch(1)
        state = QLabel(); state.setObjectName("connection"); self.status_labels.append(state); heading.addWidget(state); layout.addLayout(heading)

    def _dashboard(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.setContentsMargins(38, 30, 38, 30)
        self._header(layout, "Study"); layout.addSpacing(16)
        welcome = QLabel("Good to see you.\nWhat would you like to learn today?"); welcome.setObjectName("welcome"); layout.addWidget(welcome)
        layout.addStretch(1); row = QHBoxLayout(); row.addStretch(1)
        self.robot = RobotAvatar(); row.addWidget(self.robot); row.addStretch(1); layout.addLayout(row)
        self.robot_state = QLabel("●  IDLE  ·  Ready when you are"); self.robot_state.setObjectName("robotState"); self.robot_state.setAlignment(Qt.AlignmentFlag.AlignCenter); layout.addWidget(self.robot_state)
        actions = QHBoxLayout(); actions.addStretch(1)
        for label, index in [("Start a chat", 1), ("Open voice assistant", 2), ("Explore learning", 3)]:
            b = QPushButton(label); b.setObjectName("actionButton"); b.clicked.connect(lambda checked=False, idx=index: self.navigate(idx)); actions.addWidget(b)
        actions.addStretch(1); layout.addSpacing(18); layout.addLayout(actions); layout.addStretch(1)
        self.dashboard_hint = QLabel(); self.dashboard_hint.setObjectName("hint"); self.dashboard_hint.setAlignment(Qt.AlignmentFlag.AlignCenter); layout.addWidget(self.dashboard_hint)
        return page

    def _chat_page(self):
        page = QWidget(); page.setObjectName("chatPage")
        layout = QVBoxLayout(page); layout.setContentsMargins(42, 28, 42, 14); layout.setSpacing(12)
        top = QHBoxLayout(); top.addStretch(1)
        connection = QLabel(); connection.setObjectName("connection")
        self.status_labels.append(connection); top.addWidget(connection); layout.addLayout(top)
        self.chat_scroll = QScrollArea(); self.chat_scroll.setObjectName("messagesScroll")
        self.chat_scroll.setWidgetResizable(True); self.chat_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.chat_content = QWidget(); self.chat_content.setObjectName("messagesContent")
        self.chat_layout = QVBoxLayout(self.chat_content); self.chat_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.chat_layout.setContentsMargins(0, 8, 0, 18); self.chat_layout.setSpacing(20)
        self.chat_scroll.setWidget(self.chat_content); layout.addWidget(self.chat_scroll, 1)
        composer = QFrame(); composer.setObjectName("composer")
        composer_layout = QVBoxLayout(composer); composer_layout.setContentsMargins(14, 9, 10, 9); composer_layout.setSpacing(7)
        row = QHBoxLayout(); row.setContentsMargins(0, 0, 0, 0)
        self.input = QLineEdit(); self.input.setObjectName("composerInput")
        self.input.setPlaceholderText("Ask a follow-up question…")
        self.input.returnPressed.connect(self.send_message); row.addWidget(self.input, 1)
        self.send_button = QPushButton("➜"); self.send_button.setObjectName("sendButton")
        self.send_button.setToolTip("Send message"); self.send_button.clicked.connect(self.send_message)
        row.addWidget(self.send_button); composer_layout.addLayout(row)
        controls = QHBoxLayout(); controls.setContentsMargins(0, 0, 0, 0); controls.setSpacing(8)
        self.chat_depth_input = self._make_combo("response_depth", DEPTH_OPTIONS, "Standard")
        self.chat_subject_input = self._make_combo("subject", SUBJECT_OPTIONS, "Auto Detect")
        self.chat_depth_input.setObjectName("composerChip"); self.chat_depth_input.setMaximumWidth(125)
        self.chat_subject_input.setObjectName("composerChip"); self.chat_subject_input.setMaximumWidth(175)
        self.chat_depth_input.currentTextChanged.connect(lambda value: self._sync_profile_option("response_depth", value))
        self.chat_subject_input.currentTextChanged.connect(lambda value: self._sync_profile_option("subject", value))
        controls.addWidget(self.chat_subject_input); controls.addWidget(self.chat_depth_input); controls.addStretch(1)
        composer_layout.addLayout(controls); layout.addWidget(composer)
        footnote = QLabel("AI can make mistakes. Please verify important information.")
        footnote.setObjectName("footnote"); footnote.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footnote)
        self.load_messages()
        return page

    def _history_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.setContentsMargins(38, 30, 38, 30); self._header(layout, "Conversation History")
        self.history_list = QListWidget(); self.history_list.itemDoubleClicked.connect(self.open_history_item); layout.addWidget(self.history_list)
        row = QHBoxLayout(); load = QPushButton("Open selected"); load.setObjectName("actionButton"); load.clicked.connect(self.open_selected_history); row.addWidget(load)
        delete = QPushButton("Delete selected"); delete.clicked.connect(self.delete_selected_history); row.addWidget(delete); row.addStretch(1); layout.addLayout(row)
        return page

    def _settings_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.setContentsMargins(38, 30, 38, 30); self._header(layout, "Settings")
        panel = QFrame(); panel.setObjectName("panel"); form = QVBoxLayout(panel)
        form.addWidget(QLabel("OpenRouter API key (stored in local app settings; masked here)"))
        self.key_input = QLineEdit(); self.key_input.setEchoMode(QLineEdit.EchoMode.Password); self.key_input.setPlaceholderText("Paste API key; leave blank to keep current key"); form.addWidget(self.key_input)
        form.addWidget(QLabel("Model ID")); self.model_input = QLineEdit(); self.model_input.setText(self.setting("model", "openai/gpt-4o-mini")); form.addWidget(self.model_input)
        row = QHBoxLayout(); row.addWidget(QLabel("Temperature")); self.temperature = QDoubleSpinBox(); self.temperature.setRange(0, 2); self.temperature.setSingleStep(.1); self.temperature.setValue(float(self.setting("temperature", "0.7"))); row.addWidget(self.temperature)
        row.addWidget(QLabel("Max response tokens")); self.max_tokens = QSpinBox(); self.max_tokens.setRange(64, 8192); self.max_tokens.setValue(int(self.setting("max_tokens", "1200"))); row.addWidget(self.max_tokens); row.addStretch(1); form.addLayout(row)
        form.addWidget(QLabel("Educational response preferences"))
        preferences = QGridLayout()
        self.subject_input = self._make_combo("subject", SUBJECT_OPTIONS, "Auto Detect")
        self.depth_input = self._make_combo("response_depth", DEPTH_OPTIONS, "Standard")
        self.marks_input = self._make_combo("exam_marks", MARK_OPTIONS, "Auto")
        self.level_input = QLineEdit(str(self.setting("education_level", "")))
        self.level_input.setMaxLength(40); self.level_input.setPlaceholderText("Optional, e.g. Class 10")
        self.board_input = self._make_combo("board", BOARD_OPTIONS, "General")
        self.language_input = self._make_combo("language", LANGUAGE_OPTIONS, "Auto")
        self.difficulty_input = self._make_combo("difficulty", DIFFICULTY_OPTIONS, "Auto")
        self.display_name_input = QLineEdit(str(self.setting("display_name", "")))
        self.display_name_input.setMaxLength(80); self.display_name_input.setPlaceholderText("Optional display name")
        self.academic_session_input = QLineEdit(str(self.setting("academic_session", "")))
        self.academic_session_input.setMaxLength(20); self.academic_session_input.setPlaceholderText("Optional academic session")
        self.stream_input = QLineEdit(str(self.setting("stream", "")))
        self.stream_input.setMaxLength(60); self.stream_input.setPlaceholderText("Optional stream")
        self.profile_subjects_input = QLineEdit(str(self.setting("profile_subjects", "")))
        self.profile_subjects_input.setPlaceholderText("Learner-selected subjects, separated by commas")
        self.profile_preferences_input = QLineEdit(str(self.setting("learning_preferences", "")))
        self.profile_preferences_input.setMaxLength(500); self.profile_preferences_input.setPlaceholderText("Optional learning preferences")
        self.goals_input = QLineEdit(str(self.setting("goals", "")))
        self.goals_input.setMaxLength(500); self.goals_input.setPlaceholderText("Optional academic or future goals")
        self.subject_input.currentTextChanged.connect(self.chat_subject_input.setCurrentText)
        self.depth_input.currentTextChanged.connect(self.chat_depth_input.setCurrentText)
        self.exam_mode_input = QCheckBox("Exam mode")
        self.exam_mode_input.setChecked(str(self.setting("exam_mode", "false")).casefold() == "true")
        for row_index, left_label, left_control, right_label, right_control in (
            (0, "Subject", self.subject_input, "Answer depth", self.depth_input),
            (1, "Exam marks", self.marks_input, "Class / level", self.level_input),
            (2, "Board", self.board_input, "Language", self.language_input),
            (3, "Difficulty", self.difficulty_input, "", self.exam_mode_input),
            (4, "Display name", self.display_name_input, "Academic session", self.academic_session_input),
            (5, "Stream", self.stream_input, "Subjects", self.profile_subjects_input),
            (6, "Learning preferences", self.profile_preferences_input, "", None),
            (7, "Academic goals", self.goals_input, "", None),
        ):
            preferences.addWidget(QLabel(left_label), row_index, 0)
            preferences.addWidget(left_control, row_index, 1)
            if right_label and right_control is not None:
                preferences.addWidget(QLabel(right_label), row_index, 2)
                preferences.addWidget(right_control, row_index, 3)
            elif right_control is not None:
                preferences.addWidget(right_control, row_index, 2, 1, 2)
        form.addLayout(preferences)
        buttons = QHBoxLayout()
        save = QPushButton("Save settings"); save.setObjectName("actionButton"); save.clicked.connect(self.save_settings); buttons.addWidget(save)
        test = QPushButton("Test connection"); test.setObjectName("actionButton"); test.clicked.connect(self.test_connection); buttons.addWidget(test)
        reset = QPushButton("Reset configuration"); reset.clicked.connect(self.reset_settings); buttons.addWidget(reset); buttons.addStretch(1); form.addLayout(buttons)
        self.settings_result = QLabel("API keys are never written to the application log."); self.settings_result.setObjectName("hint"); form.addWidget(self.settings_result)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(panel); layout.addWidget(scroll, 1); return page

    def _make_combo(self, key, options, default):
        combo = QComboBox(); combo.addItems(options)
        combo.setCurrentText(str(self.setting(key, default)))
        return combo

    def _sync_profile_option(self, key, value):
        control = getattr(self, "subject_input" if key == "subject" else "depth_input", None)
        if control is not None and control.currentText() != value:
            control.setCurrentText(value)

    def _simple_page(self, name):
        page = QWidget(); layout = QVBoxLayout(page); layout.setContentsMargins(38, 30, 38, 30); self._header(layout, name); layout.addStretch(1)
        panel = QFrame(); panel.setObjectName("panel"); pl = QVBoxLayout(panel); msg = QLabel(f"{name} is scheduled for a later development stage."); msg.setObjectName("hint"); msg.setAlignment(Qt.AlignmentFlag.AlignCenter); pl.addWidget(msg)
        layout.addWidget(panel); layout.addStretch(1); return page

    def setting(self, key, default=""):
        return self.store.value(key, default)

    def response_profile(self):
        from core.student_profile import StudentProfile
        subjects = tuple(dict.fromkeys(
            item.strip() for item in self.profile_subjects_input.text().split(",") if item.strip()
        ))[:25]
        student = StudentProfile.from_dict({
            "student_id": str(self.setting("student_id", "")),
            "display_name": self.display_name_input.text().strip(),
            "class_level": self.level_input.text().strip(),
            "board": "" if self.board_input.currentText() == "General" else self.board_input.currentText(),
            "academic_session": self.academic_session_input.text().strip(),
            "stream": self.stream_input.text().strip(),
            "subjects": list(subjects),
            "preferred_language": self.language_input.currentText(),
            "learning_preferences": self.profile_preferences_input.text().strip(),
            "goals": self.goals_input.text().strip(),
        })
        return ResponseProfile(
            subject=self.subject_input.currentText(),
            depth=self.depth_input.currentText(),
            marks=self.marks_input.currentText(),
            education_level=student.class_level,
            board=self.board_input.currentText(),
            language=self.language_input.currentText(),
            difficulty=self.difficulty_input.currentText(),
            exam_mode=self.exam_mode_input.isChecked(),
            student_profile=student,
        )

    def client(self):
        saved = self.setting("api_key", "")
        key = self.key_input.text().strip() if hasattr(self, "key_input") and self.key_input.text().strip() else (reveal_secret(saved) if saved else "")
        if not key:
            import os
            key = os.getenv("OPENROUTER_API_KEY", "")
        import os
        model = self.model_input.text().strip() if hasattr(self, "model_input") and self.model_input.text().strip() else self.setting("model", os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"))
        temp = self.temperature.value() if hasattr(self, "temperature") else float(self.setting("temperature", "0.7"))
        tokens = self.max_tokens.value() if hasattr(self, "max_tokens") else int(self.setting("max_tokens", "1200"))
        return OpenRouterClient(key, model, temp, tokens)

    def refresh_status(self, status=None):
        if status is None:
            import os
            status = "DISCONNECTED · Configure API key" if not (self.setting("api_key", "") or os.getenv("OPENROUTER_API_KEY")) else "DISCONNECTED · Test connection"
        for label in self.status_labels: label.setText("●  " + status)
        self.dashboard_hint.setText("AI not connected. Add an OpenRouter key in Settings." if status.startswith("DISCONNECTED") else "AI connection: " + status)

    def _append_bubble(self, role, content, source_prompt="", source_history=None, conversation_id=None):
        frame = QFrame()
        frame.setObjectName("userMessageRow" if role == "user" else "assistantMessage")
        row = QHBoxLayout(frame); row.setContentsMargins(0, 0, 0, 0)
        if role == "user":
            row.addStretch(1)
            message = QFrame(); message.setObjectName("userMessagePill")
            box = QVBoxLayout(message); box.setContentsMargins(14, 8, 14, 8)
            row.addWidget(message, 0, Qt.AlignmentFlag.AlignRight)
        else:
            box = QVBoxLayout()
            avatar_row = QHBoxLayout()
            avatar = QLabel("✦"); avatar.setObjectName("assistantAvatar")
            title = QLabel("GYANBANDHU"); title.setObjectName("assistantName")
            avatar_row.addWidget(avatar); avatar_row.addWidget(title); avatar_row.addStretch(1)
            box.addLayout(avatar_row)
            row.addLayout(box)
        browser = QTextBrowser(); browser.setObjectName("messageText")
        browser.setOpenExternalLinks(False); browser.setReadOnly(True)
        browser.document().setDefaultStyleSheet(markdown_stylesheet())
        browser.setHtml(markdown_html(content))
        browser.setMaximumHeight(max(66, min(560, 52 + len(content) // 2)))
        box.addWidget(browser)
        if role != "user":
            actions = QHBoxLayout(); actions.setContentsMargins(0, 2, 0, 0)
            copy = QPushButton("Copy"); copy.setObjectName("messageAction")
            copy.clicked.connect(lambda checked=False, text=content: self.copy_text(text)); actions.addWidget(copy)
            if source_prompt:
                for label, action in (("Regenerate", "regenerate"), ("Simpler", "simpler"),
                                      ("Example", "example"), ("Summarize", "summarize"),
                                      ("Translate", "translate"), ("Practice", "practice")):
                    button = QPushButton(label); button.setObjectName("messageAction")
                    button.clicked.connect(
                        lambda checked=False, name=action, prompt=source_prompt,
                        history=list(source_history or []), answer=content,
                        cid=conversation_id: self.run_response_action(name, prompt, history, answer, cid)
                    )
                    actions.addWidget(button)
            actions.addStretch(1); box.addLayout(actions)
        self.chat_layout.addWidget(frame)
        self.chat_scroll.verticalScrollBar().setValue(self.chat_scroll.verticalScrollBar().maximum())

    def copy_text(self, text):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(text)

    def clear_chat(self):
        while self.chat_layout.count():
            item = self.chat_layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()

    def load_messages(self):
        self.clear_chat()
        history, last_prompt, prompt_history = [], "", []
        for msg in self.db.messages(self.conversation_id):
            if msg["role"] == "user":
                last_prompt, prompt_history = msg["content"], list(history)
            self._append_bubble(
                msg["role"], msg["content"], last_prompt, prompt_history,
                self.conversation_id,
            )
            history.append({"role": msg["role"], "content": msg["content"]})

    def new_conversation(self):
        if self.worker and self.worker.isRunning(): return
        self.conversation_id = self.db.create(); self.refresh_chat_sidebar()
        self.load_messages(); self.navigate(1)

    def send_message(self):
        prompt = self.input.text().strip()
        if not prompt or (self.worker and self.worker.isRunning()): return
        client = self.client()
        if not client.api_key:
            QMessageBox.information(self, "Configure OpenRouter", "Add an OpenRouter API key in Settings before sending a message.")
            self.navigate(6); return
        history = self.db.messages(self.conversation_id)
        self.input.clear(); self.db.add_message(self.conversation_id, "user", prompt); self._append_bubble("user", prompt)
        self.set_busy(True, "Thinking")
        self.worker = Worker("chat", client, history, prompt, self.response_profile(),
                             self.conversation_id, history)
        self.worker.succeeded.connect(self.task_succeeded); self.worker.failed.connect(self.task_failed); self.worker.start()

    def run_response_action(self, action, source_prompt, source_history, answer, conversation_id):
        if self.worker and self.worker.isRunning():
            return
        client = self.client()
        if not client.api_key:
            QMessageBox.information(self, "Configure OpenRouter", "Add an OpenRouter API key in Settings before sending a message.")
            self.navigate(6); return
        if action == "regenerate":
            prompt, history = source_prompt, source_history
        else:
            action_prompts = {
                "simpler": "Explain the previous answer more simply, using clear short sentences.",
                "example": "Give a worked example that illustrates the previous answer.",
                "summarize": "Summarize the previous answer in a few concise bullet points.",
                "translate": "Translate the previous answer into the language of my original question.",
                "practice": "Create three practice questions about the previous answer, followed by a clearly labelled answer key.",
            }
            prompt = action_prompts[action]
            history = source_history + [
                {"role": "user", "content": source_prompt},
                {"role": "assistant", "content": answer},
            ]
            self.db.add_message(conversation_id, "user", prompt)
            if conversation_id == self.conversation_id:
                self._append_bubble("user", prompt)
        self.set_busy(True, "Thinking")
        self.worker = Worker("chat", client, history, prompt, self.response_profile(),
                             conversation_id, history)
        self.worker.succeeded.connect(self.task_succeeded); self.worker.failed.connect(self.task_failed); self.worker.start()

    def set_busy(self, busy, expression="Idle"):
        self.send_button.setEnabled(not busy); self.input.setEnabled(not busy)
        self.robot.set_expression(expression); self.robot_state.setText("●  " + ("THINKING" if busy else "IDLE"))

    def task_succeeded(self, task, result):
        self.set_busy(False)
        if task == "chat":
            worker = self.worker
            conversation_id = worker.conversation_id
            self.db.add_message(conversation_id, "assistant", result)
            self.refresh_chat_sidebar()
            if conversation_id == self.conversation_id:
                self._append_bubble(
                    "assistant", result, worker.prompt, worker.history, conversation_id
                )
        elif task == "test":
            self.refresh_status("CONNECTED"); self.settings_result.setText("Connection verified. OpenRouter accepted a real test request.")

    def task_failed(self, task, message):
        self.set_busy(False); logging.warning("AI operation failed: %s", message)
        status = "INVALID API KEY" if "Invalid API key" in message or "unsupported characters" in message else "PROVIDER UNAVAILABLE"
        self.refresh_status(status)
        if task == "test": self.settings_result.setText(message)
        else: self._append_bubble("assistant", "**I couldn't complete that request.** " + message)

    def save_settings(self):
        key = self.key_input.text().strip()
        if key and not key.isascii():
            self.settings_result.setText("API keys must contain only ASCII characters. Paste only the key, without surrounding text.")
            return False
        if key: self.store.setValue("api_key", protect_secret(key))
        self.store.setValue("model", self.model_input.text().strip() or "openai/gpt-4o-mini")
        self.store.setValue("temperature", self.temperature.value()); self.store.setValue("max_tokens", self.max_tokens.value())
        self.store.setValue("subject", self.subject_input.currentText())
        self.store.setValue("response_depth", self.depth_input.currentText())
        self.store.setValue("exam_marks", self.marks_input.currentText())
        self.store.setValue("education_level", self.level_input.text().strip())
        self.store.setValue("display_name", self.display_name_input.text().strip())
        self.store.setValue("academic_session", self.academic_session_input.text().strip())
        self.store.setValue("stream", self.stream_input.text().strip())
        self.store.setValue("profile_subjects", self.profile_subjects_input.text().strip())
        self.store.setValue("learning_preferences", self.profile_preferences_input.text().strip())
        self.store.setValue("goals", self.goals_input.text().strip())
        self.store.setValue("board", self.board_input.currentText())
        self.store.setValue("language", self.language_input.currentText())
        self.store.setValue("difficulty", self.difficulty_input.currentText())
        self.store.setValue("exam_mode", self.exam_mode_input.isChecked())
        self.store.sync()
        self.key_input.clear(); self.settings_result.setText("Settings saved. Test the connection to verify access."); self.refresh_status()
        return True

    def reset_settings(self):
        for key in ("api_key", "model", "temperature", "max_tokens", "subject",
                    "response_depth", "exam_marks", "education_level", "board",
                    "language", "difficulty", "exam_mode", "display_name",
                    "academic_session", "stream", "profile_subjects", "learning_preferences", "goals"):
            self.store.remove(key)
        self.key_input.clear(); self.model_input.setText("openai/gpt-4o-mini"); self.temperature.setValue(.7); self.max_tokens.setValue(1200)
        self.subject_input.setCurrentText("Auto Detect"); self.depth_input.setCurrentText("Standard")
        self.marks_input.setCurrentText("Auto"); self.level_input.clear(); self.board_input.setCurrentText("General")
        self.display_name_input.clear(); self.academic_session_input.clear(); self.stream_input.clear()
        self.profile_subjects_input.clear(); self.profile_preferences_input.clear()
        self.goals_input.clear()
        self.language_input.setCurrentText("Auto"); self.difficulty_input.setCurrentText("Auto")
        self.exam_mode_input.setChecked(False)
        self.settings_result.setText("Local settings reset. Environment variables remain available."); self.refresh_status()

    def test_connection(self):
        if self.worker and self.worker.isRunning(): return
        if self.key_input.text().strip() and not self.save_settings(): return
        self.refresh_status("CONNECTING"); self.settings_result.setText("Contacting OpenRouter…")
        self.worker = Worker("test", self.client()); self.worker.succeeded.connect(self.task_succeeded); self.worker.failed.connect(self.task_failed); self.worker.start()

    def refresh_history(self):
        self.history_list.clear()
        for convo in self.db.list_conversations():
            item = QListWidgetItem(convo["title"]); item.setData(Qt.ItemDataRole.UserRole, convo["id"]); self.history_list.addItem(item)

    def open_history_item(self, item):
        self.conversation_id = item.data(Qt.ItemDataRole.UserRole); self.load_messages(); self.navigate(1)

    def open_selected_history(self):
        if self.history_list.currentItem(): self.open_history_item(self.history_list.currentItem())

    def delete_selected_history(self):
        item = self.history_list.currentItem()
        if not item: return
        if QMessageBox.question(self, "Delete conversation", "Delete this saved conversation?") == QMessageBox.StandardButton.Yes:
            cid = item.data(Qt.ItemDataRole.UserRole); self.db.delete(cid); self.refresh_history(); self.refresh_chat_sidebar()
            if cid == self.conversation_id: self.new_conversation()

    def navigate(self, index):
        if index == 5: self.refresh_history()
        if hasattr(self, "chat_sidebar"):
            self.chat_sidebar.setVisible(index == 1)
            if index == 1:
                self.refresh_chat_sidebar()
        self.stack.setCurrentIndex(index)
        for name, button in self.buttons.items():
            button.setChecked(self.PAGES.index(name) == index)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning(): self.worker.wait(1500)
        super().closeEvent(event)
