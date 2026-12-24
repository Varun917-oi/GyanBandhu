const API_BASE_URL = (window.GYANBANDHU_API_BASE_URL || window.location.origin).replace(/\/+$/, "");
const API_URL = `${API_BASE_URL}/api/chat`;
const STATUS_URL = `${API_BASE_URL}/api/status`;
const AUTH_CONFIG_URL = `${API_BASE_URL}/api/auth/config`;
const AUTH_VERIFY_URL = `${API_BASE_URL}/api/auth/verify`;
const CONVERSATIONS_KEY = "gyanbandhu.conversations.v1";
const LEARNER_PROFILE_KEY = "gyanbandhu.learner-profile.v1";
const GOOGLE_TOKEN_KEY = "gyanbandhu.google.id_token";

const loginScreen = document.querySelector("#loginScreen");
const loginMessage = document.querySelector("#loginMessage");
const googleSignInButton = document.querySelector("#googleSignInButton");
const learnerProfileScreen = document.querySelector("#learnerProfileScreen");
const learnerProfileForm = document.querySelector("#learnerProfileForm");
const educationLevelInput = document.querySelector("#educationLevelInput");
const studentDisplayNameInput = document.querySelector("#studentDisplayNameInput");
const educationBoardInput = document.querySelector("#educationBoardInput");
const academicSessionInput = document.querySelector("#academicSessionInput");
const streamInput = document.querySelector("#streamInput");
const subjectsInput = document.querySelector("#subjectsInput");
const preferredLanguageInput = document.querySelector("#preferredLanguageInput");
const learningPreferencesInput = document.querySelector("#learningPreferencesInput");
const learnerGoalsInput = document.querySelector("#learnerGoalsInput");
const learnerProfileMessage = document.querySelector("#learnerProfileMessage");
const learnerProfileTitle = document.querySelector("#learnerProfileTitle");
const profileAdvancedFields = document.querySelector("#profileAdvancedFields");
const saveLearnerProfileButton = document.querySelector("#saveLearnerProfile");
const cancelLearnerProfileButton = document.querySelector("#cancelLearnerProfile");
const learnerProfileSummary = document.querySelector("#learnerProfileSummary");
const appShell = document.querySelector("#appShell");
const conversationList = document.querySelector("#conversationList");
const conversationSearch = document.querySelector("#conversationSearch");
const messages = document.querySelector("#messages");
const chatForm = document.querySelector("#chatForm");
const promptInput = document.querySelector("#promptInput");
const sendButton = document.querySelector("#sendButton");
const subjectInput = document.querySelector("#subjectInput");
const depthInput = document.querySelector("#depthInput");
const teachingModeInput = document.querySelector("#teachingModeInput");
const settingsMessage = document.querySelector("#settingsMessage");
const tutorView = document.querySelector("#tutorView");
const settingsView = document.querySelector("#settingsView");
const moduleView = document.querySelector("#moduleView");
const conversationRail = document.querySelector(".conversation-rail");
const tutorNav = document.querySelector("#tutorNav");
const settingsNav = document.querySelector("#settingsNav");
const connectionStatus = document.querySelector("#connectionStatus");
const keyStatus = document.querySelector("#keyStatus");
const railNote = document.querySelector(".rail-note");
const signedInUser = document.querySelector("#signedInUser");
const signOutButton = document.querySelector("#signOutButton");

let activeConversation = null;
let activeUser = null;
let activeLearnerProfile = null;
let editingLearnerProfile = false;
let conversations = [];
let storageAvailable = true;

const SAFE_MARKDOWN_TAGS = new Set([
  "a", "blockquote", "br", "code", "div", "em", "h1", "h2", "h3", "h4",
  "hr", "li", "ol", "p", "pre", "span", "strong", "sub", "sup", "table",
  "tbody", "td", "th", "thead", "tr", "ul",
]);
const FOLLOW_UP_ACTIONS = [
  { label: "Regenerate", regenerate: true },
  { label: "Simpler", prompt: "Explain the previous answer more simply, using clear short sentences." },
  { label: "Example", prompt: "Give a worked example that illustrates the previous answer." },
  { label: "Summarize", prompt: "Summarize the previous answer in a few concise bullet points." },
  { label: "Translate", prompt: "Translate the previous answer into the language of my original question." },
  { label: "Practice", prompt: "Create three practice questions about the previous answer, followed by a clearly labelled answer key." },
];

function appendSafeMarkdown(parent, html) {
  const parsed = new DOMParser().parseFromString(html, "text/html");
  function copyNode(source, target) {
    if (source.nodeType === Node.TEXT_NODE) {
      target.append(document.createTextNode(source.nodeValue));
      return;
    }
    if (source.nodeType !== Node.ELEMENT_NODE) return;
    const tag = source.tagName.toLowerCase();
    if (!SAFE_MARKDOWN_TAGS.has(tag)) {
      source.childNodes.forEach((child) => copyNode(child, target));
      return;
    }
    const element = document.createElement(tag);
    for (const attribute of source.attributes) {
      if (attribute.name === "class" && /^[a-zA-Z0-9 _-]{1,160}$/.test(attribute.value)) {
        element.className = attribute.value;
      } else if (tag === "a" && attribute.name === "href") {
        try {
          const url = new URL(attribute.value);
          if (["http:", "https:", "mailto:"].includes(url.protocol)) element.href = url.href;
        } catch {
          continue;
        }
      }
    }
    source.childNodes.forEach((child) => copyNode(child, element));
    target.append(element);
  }
  parsed.body.childNodes.forEach((child) => copyNode(child, parent));
}

function conversationStorageKey(userId) {
  return `${CONVERSATIONS_KEY}.${encodeURIComponent(userId)}`;
}

function learnerProfileStorageKey(userId) {
  return `${LEARNER_PROFILE_KEY}.${encodeURIComponent(userId)}`;
}

function newStudentId() {
  if (window.crypto?.randomUUID) return window.crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (char) => {
    const random = Math.floor(Math.random() * 16);
    return (char === "x" ? random : (random & 3) | 8).toString(16);
  });
}

function normalizeStudentProfile(parsed, user = null) {
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new Error("The saved learning profile has an invalid format.");
  }
  const educationLevel = parsed.class_level ?? parsed.education_level;
  const goals = parsed.goals;
  if (typeof educationLevel !== "string" || !educationLevel.trim() || educationLevel.length > 40 ||
      typeof goals !== "string" || !goals.trim() || goals.length > 500) {
    throw new Error("The saved learning profile has an invalid format.");
  }
  const subjects = parsed.subjects ?? [];
  if (!Array.isArray(subjects) || subjects.length > 25 || subjects.some((subject) =>
    typeof subject !== "string" || !subject.trim() || subject.length > 80)) {
    throw new Error("The saved subject list has an invalid format.");
  }
  const list = (value) => Array.isArray(value) ? value : [];
  const textField = (value, limit, fallback = "") =>
    typeof value === "string" && value.length <= limit ? value.trim() : fallback;
  return {
    schema_version: 2,
    student_id: textField(parsed.student_id, 64) || newStudentId(),
    display_name: textField(parsed.display_name, 80, user?.name || ""),
    class_level: educationLevel.trim(),
    education_level: educationLevel.trim(),
    board: textField(parsed.board, 80),
    academic_session: textField(parsed.academic_session, 20),
    stream: textField(parsed.stream, 60),
    subjects: [...new Set(subjects.map((subject) => subject.trim()))],
    preferred_language: ["Auto", "English", "Hindi"].includes(parsed.preferred_language)
      ? parsed.preferred_language : "Auto",
    learning_preferences: textField(parsed.learning_preferences, 500),
    goals: goals.trim(),
    // These stay empty until a real app module records measured learner activity.
    assessment_history: list(parsed.assessment_history),
    topic_mastery: list(parsed.topic_mastery),
    revision_requirements: list(parsed.revision_requirements),
  };
}

function loadLearnerProfile(userId) {
  const stored = localStorage.getItem(learnerProfileStorageKey(userId));
  if (!stored) return null;
  const profile = normalizeStudentProfile(
    JSON.parse(stored), activeUser?.id === userId ? activeUser : null,
  );
  // Migrate the previous two-field onboarding profile once and keep its student ID stable.
  localStorage.setItem(learnerProfileStorageKey(userId), JSON.stringify(profile));
  return profile;
}

function loadConversations(userId) {
  const stored = localStorage.getItem(conversationStorageKey(userId));
  if (!stored) return [];
  const parsed = JSON.parse(stored);
  if (!Array.isArray(parsed) || parsed.some((item) =>
    !item || typeof item.id !== "string" || typeof item.title !== "string" ||
    typeof item.updated !== "string" || !Array.isArray(item.messages)
  )) {
    throw new Error("Saved chat history has an invalid format.");
  }
  return parsed;
}

function saveConversations() {
  if (!storageAvailable || !activeUser) return false;
  try {
    localStorage.setItem(conversationStorageKey(activeUser.id), JSON.stringify(conversations));
    return true;
  } catch (error) {
    storageAvailable = false;
    railNote.textContent = `Browser storage unavailable; new history won't be saved. ${error.message}`;
    return false;
  }
}

function setConnection(configured) {
  keyStatus.textContent = configured ? "AI ready" : "AI unavailable";
  connectionStatus.textContent = configured
    ? "Shared AI service is ready"
    : "Shared AI service is unavailable";
  document.querySelectorAll(".status-dot").forEach((dot) => {
    dot.classList.toggle("ready", configured);
    dot.classList.toggle("error", !configured);
  });
}

function showView(view) {
  const isSettings = view === "settings";
  const isTutor = view === "tutor";
  const isModule = !isTutor;
  tutorView.hidden = !isTutor;
  settingsView.hidden = !isSettings;
  moduleView.hidden = !isModule;
  conversationRail.hidden = !isTutor;
  appShell.classList.toggle("module-mode", isModule);
  tutorNav.classList.toggle("active", isTutor);
  settingsNav.classList.toggle("active", isSettings);
  document.querySelectorAll("[data-module]").forEach((button) => button.classList.toggle("active", button.dataset.module === view));
  const title = isTutor ? "AI Tutor" : window.GyanbandhuModules?.render(view) || view;
  document.querySelector("#pageTitle").textContent = title;
}

function dateGroup(updated) {
  const date = new Date(updated);
  const today = new Date();
  const startOfToday = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  const startOfDate = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  const days = Math.floor((startOfToday - startOfDate) / 86400000);
  if (days <= 0) return "TODAY";
  if (days === 1) return "YESTERDAY";
  if (days < 7) return "LAST 7 DAYS";
  return "OLDER";
}

function renderConversations() {
  const query = conversationSearch.value.trim().toLocaleLowerCase();
  const visible = conversations.filter((item) => item.title.toLocaleLowerCase().includes(query));
  const groups = new Map();
  visible.forEach((item) => {
    const group = dateGroup(item.updated);
    if (!groups.has(group)) groups.set(group, []);
    groups.get(group).push(item);
  });
  conversationList.replaceChildren();
  groups.forEach((items, group) => {
    const heading = document.createElement("p");
    heading.className = "conversation-group";
    heading.textContent = group;
    conversationList.append(heading);
    items.forEach((item) => {
      const button = document.createElement("button");
      button.className = `conversation-item${item.id === activeConversation ? " selected" : ""}`;
      button.type = "button";
      button.textContent = item.title || "New conversation";
      button.title = button.textContent;
      button.addEventListener("click", () => openConversation(item.id));
      conversationList.append(button);
    });
  });
}

function appendMessage(role, content, isError = false, html = null, followUp = null) {
  const row = document.createElement("article");
  row.className = `message-row ${role}${isError ? " message-error" : ""}`;
  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  if (role !== "user") {
    const label = document.createElement("p");
    label.className = "message-label";
    label.textContent = "✦ GYANBANDHU";
    bubble.append(label);
  }
  const body = document.createElement("div");
  body.className = "message-content";
  if (role !== "user" && typeof html === "string") appendSafeMarkdown(body, html);
  else body.textContent = content;
  bubble.append(body);
  if (role === "assistant" && !isError && followUp) {
    const actions = document.createElement("div");
    actions.className = "message-actions";
    FOLLOW_UP_ACTIONS.forEach((action) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "message-action";
      button.textContent = action.label;
      button.addEventListener("click", () => runFollowUp(action, followUp));
      actions.append(button);
    });
    bubble.append(actions);
  }
  row.append(bubble);
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
  return row;
}

function renderWelcome() {
  const card = document.createElement("div");
  card.className = "welcome-card";
  const spark = document.createElement("div");
  spark.className = "welcome-spark";
  spark.textContent = "✦";
  const eyebrow = document.createElement("p");
  eyebrow.className = "eyebrow";
  eyebrow.textContent = "A LITTLE CURIOSITY GOES A LONG WAY";
  const heading = document.createElement("h3");
  heading.textContent = "What would you like to learn today?";
  const note = document.createElement("p");
  note.textContent = "Ask a question, explore an idea, or work through a problem together.";
  card.append(spark, eyebrow, heading, note);
  messages.replaceChildren(card);
}

function renderMessages(conversation) {
  messages.replaceChildren();
  if (!conversation.messages.length) {
    renderWelcome();
    return;
  }
  const history = [];
  let lastPrompt = null;
  let promptHistory = [];
  conversation.messages.forEach((message) => {
    if (message.role === "user") {
      lastPrompt = message.content;
      promptHistory = history.slice();
      appendMessage(message.role, message.content);
    } else {
      appendMessage(
        message.role,
        message.content,
        false,
        message.html,
        lastPrompt ? { prompt: lastPrompt, history: promptHistory, answer: message.content } : null,
      );
    }
    history.push({ role: message.role, content: message.content });
  });
}

function openConversation(conversationId) {
  activeConversation = conversationId;
  const conversation = conversations.find((item) => item.id === conversationId);
  if (!conversation) {
    connectionStatus.textContent = "That conversation is not available in this browser.";
    return;
  }
  renderMessages(conversation);
  formatSavedAnswers(conversation);
  renderConversations();
  showView("tutor");
}

function createConversation() {
  if (!activeUser) return;
  const now = new Date().toISOString();
  const conversation = {
    id: crypto.randomUUID(),
    title: "New conversation",
    created: now,
    updated: now,
    messages: [],
  };
  conversations.unshift(conversation);
  activeConversation = conversation.id;
  saveConversations();
  renderMessages(conversation);
  renderConversations();
  showView("tutor");
  promptInput.focus();
}

function currentConversation() {
  return conversations.find((item) => item.id === activeConversation);
}

async function formatSavedAnswers(conversation) {
  const missing = conversation.messages.filter((message) =>
    message.role === "assistant" && typeof message.html !== "string"
  );
  try {
    for (let offset = 0; offset < missing.length; offset += 24) {
      const batch = missing.slice(offset, offset + 24);
      const response = await fetch(`${API_BASE_URL}/api/render`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers: batch.map((message) => message.content) }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload.error || `Markdown service request failed (HTTP ${response.status}).`);
      }
      if (!Array.isArray(payload.answers_html) || payload.answers_html.length !== batch.length ||
          payload.answers_html.some((html) => typeof html !== "string")) {
        throw new Error("Markdown service returned an invalid response.");
      }
      batch.forEach((message, index) => {
        message.html = payload.answers_html[index];
      });
    }
    if (missing.length) {
      saveConversations();
      if (activeConversation === conversation.id) renderMessages(conversation);
    }
  } catch (error) {
    railNote.textContent = `Saved answers could not be formatted. ${error.message}`;
  }
}

async function requestAnswer(conversation, historyOverride = null, promptOverride = null) {
  const recentMessages = conversation.messages.slice(-25);
  const latestMessage = recentMessages[recentMessages.length - 1];
  const history = (historyOverride || recentMessages.slice(0, -1)).slice(-24);
  const response = await fetch(API_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${sessionStorage.getItem(GOOGLE_TOKEN_KEY) || ""}`,
    },
    body: JSON.stringify({
      prompt: promptOverride || latestMessage.content,
      history,
      profile: {
        subject: subjectInput.value,
        depth: depthInput.value,
        teaching_mode: teachingModeInput.value,
        ...activeLearnerProfile,
      },
    }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload.error || `AI service request failed (HTTP ${response.status}).`);
    error.status = response.status;
    throw error;
  }
  if (typeof payload.answer !== "string" || !payload.answer.trim()) {
    throw new Error("AI service returned an empty or invalid response.");
  }
  return { content: payload.answer, html: typeof payload.answer_html === "string" ? payload.answer_html : null };
}

async function sendPrompt(prompt, options = {}) {
  const conversation = currentConversation();
  if (!prompt || !conversation || sendButton.disabled) return;

  if (options.includePrompt !== false) {
    if (options.preserveInput !== true) promptInput.value = "";
    conversation.messages.push({ role: "user", content: prompt });
    if (conversation.title === "New conversation") conversation.title = prompt.slice(0, 55);
    conversation.updated = new Date().toISOString();
    saveConversations();
    renderMessages(conversation);
  }
  const pending = appendMessage("assistant", "Thinking…");
  pending.classList.add("thinking");
  sendButton.disabled = true;
  try {
    const answer = await requestAnswer(conversation, options.history, prompt);
    conversation.messages.push({ role: "assistant", content: answer.content, html: answer.html });
    conversation.updated = new Date().toISOString();
    saveConversations();
    renderMessages(conversation);
    renderConversations();
  } catch (error) {
    pending.remove();
    if (error.status === 401) {
      signOut("Your Google sign-in expired. Please sign in again.");
    } else {
      appendMessage("assistant", `I couldn't complete that request. ${error.message}`, true);
    }
  } finally {
    sendButton.disabled = false;
    if (activeUser) promptInput.focus();
  }
}

function runFollowUp(action, followUp) {
  if (action.regenerate) {
    sendPrompt(followUp.prompt, {
      history: followUp.history,
      includePrompt: false,
      preserveInput: true,
    });
    return;
  }
  sendPrompt(action.prompt, {
    history: [
      ...followUp.history,
      { role: "user", content: followUp.prompt },
      { role: "assistant", content: followUp.answer },
    ],
    preserveInput: true,
  });
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendPrompt(promptInput.value.trim());
});

promptInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

conversationSearch.addEventListener("input", renderConversations);
document.querySelector("#newConversation").addEventListener("click", createConversation);
signOutButton.addEventListener("click", () => signOut("You have signed out."));
tutorNav.addEventListener("click", () => showView("tutor"));
settingsNav.addEventListener("click", () => showView("settings"));
document.querySelectorAll("[data-module]").forEach((button) => {
  button.addEventListener("click", () => showView(button.dataset.module));
});
document.querySelector("#openSettings").addEventListener("click", () => showView("settings"));

async function refreshConnection() {
  setConnection(false);
  settingsMessage.textContent = "Checking AI service…";
  try {
    const response = await fetch(STATUS_URL);
    if (!response.ok) throw new Error(`AI service returned HTTP ${response.status}.`);
    const payload = await response.json();
    const configured = payload.ready === true;
    setConnection(configured);
    settingsMessage.textContent = configured
      ? "The shared AI service is ready. No personal API key is needed."
      : "The shared AI service is not configured yet. Please try again later.";
  } catch (error) {
    setConnection(false);
    settingsMessage.textContent = `The shared AI service could not be reached. ${error.message}`;
  }
}

function setLearnerProfileMessage(message, isError = false) {
  learnerProfileMessage.textContent = message;
  learnerProfileMessage.classList.toggle("error", isError);
}

function showLearnerProfileScreen({ editing = false, message = "" } = {}) {
  editingLearnerProfile = editing;
  profileAdvancedFields.open = editing;
  learnerProfileTitle.textContent = editing
    ? "Update your learning profile"
    : "Get a tutor that fits you";
  educationLevelInput.value = activeLearnerProfile?.education_level || "";
  studentDisplayNameInput.value = activeLearnerProfile?.display_name || activeUser?.name || "";
  educationBoardInput.value = activeLearnerProfile?.board || "";
  academicSessionInput.value = activeLearnerProfile?.academic_session || "";
  streamInput.value = activeLearnerProfile?.stream || "";
  subjectsInput.value = (activeLearnerProfile?.subjects || []).join(", ");
  preferredLanguageInput.value = activeLearnerProfile?.preferred_language || "Auto";
  learningPreferencesInput.value = activeLearnerProfile?.learning_preferences || "";
  learnerGoalsInput.value = activeLearnerProfile?.goals || "";
  saveLearnerProfileButton.textContent = editing ? "Save changes" : "Save and continue";
  cancelLearnerProfileButton.hidden = !editing;
  setLearnerProfileMessage(message);
  loginScreen.hidden = true;
  appShell.hidden = true;
  learnerProfileScreen.hidden = false;
  educationLevelInput.focus();
}

function updateLearnerProfileSummary() {
  if (!activeLearnerProfile) return;
  const summary = [
    `Study level: ${activeLearnerProfile.education_level}`,
    activeLearnerProfile.board && `Board: ${activeLearnerProfile.board}`,
    activeLearnerProfile.academic_session && `Session: ${activeLearnerProfile.academic_session}`,
    activeLearnerProfile.stream && `Stream: ${activeLearnerProfile.stream}`,
    activeLearnerProfile.subjects.length && `Subjects: ${activeLearnerProfile.subjects.join(", ")}`,
    `Goals: ${activeLearnerProfile.goals}`,
  ].filter(Boolean);
  learnerProfileSummary.textContent = summary.join(" · ");
}

function openAuthenticatedWorkspace() {
  learnerProfileScreen.hidden = true;
  appShell.hidden = false;
  window.GyanbandhuModules?.initialize({
    root: moduleView,
    apiBase: API_BASE_URL,
    userId: activeUser.id,
    getProfile: () => activeLearnerProfile,
    updateProfile: (profile) => {
      activeLearnerProfile = normalizeStudentProfile({ ...activeLearnerProfile, ...profile }, activeUser);
      try { localStorage.setItem(learnerProfileStorageKey(activeUser.id), JSON.stringify(activeLearnerProfile)); }
      catch (error) { throw new Error(`Could not save this profile in browser storage. ${error.message}`); }
      updateLearnerProfileSummary();
    },
    askAI: async (prompt, selectedSubject = "Auto Detect") => {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${sessionStorage.getItem(GOOGLE_TOKEN_KEY) || ""}` },
        body: JSON.stringify({ prompt, history: [], profile: { subject: selectedSubject, depth: "Standard", teaching_mode: "Teach Me", ...activeLearnerProfile } }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        if (response.status === 401) signOut("Your Google sign-in expired. Please sign in again.");
        throw new Error(payload.error || `AI service request failed (HTTP ${response.status}).`);
      }
      if (typeof payload.answer !== "string" || !payload.answer.trim()) throw new Error("AI service returned an empty response.");
      return payload.answer;
    },
    goTutor: (prompt, subject = "Auto Detect") => {
      showView("tutor");
      if ([...subjectInput.options].some((option) => option.value === subject)) subjectInput.value = subject;
      if (prompt) { createConversation(); promptInput.value = prompt; chatForm.requestSubmit(); }
      else promptInput.focus();
    },
    editProfile: () => showLearnerProfileScreen({ editing: true }),
    getConversations: () => conversations,
    deleteLocalAccountData: () => {
      localStorage.removeItem(learnerProfileStorageKey(activeUser.id));
      localStorage.removeItem(conversationStorageKey(activeUser.id));
      localStorage.removeItem(`gyanbandhu.learning-data.v1.${encodeURIComponent(activeUser.id)}`);
      signOut("Local data for this account was deleted from this browser.");
    },
  });
  storageAvailable = true;
  try {
    conversations = loadConversations(activeUser.id);
  } catch (error) {
    storageAvailable = false;
    railNote.textContent = `Saved history could not be loaded. New chats will stay in memory only. ${error.message}`;
    conversations = [];
  }
  conversations.sort((left, right) => right.updated.localeCompare(left.updated));
  updateLearnerProfileSummary();
  if (conversations.length) {
    renderConversations();
    openConversation(conversations[0].id);
  } else {
    createConversation();
  }
  refreshConnection();
}

function saveLearnerProfile(event) {
  event.preventDefault();
  if (!activeUser) {
    setLearnerProfileMessage("Sign in again before saving your profile.", true);
    return;
  }
  const educationLevel = educationLevelInput.value.trim();
  const goals = learnerGoalsInput.value.trim();
  if (!educationLevel || educationLevel.length > 40) {
    setLearnerProfileMessage("Enter a study level using no more than 40 characters.", true);
    educationLevelInput.focus();
    return;
  }
  if (!goals || goals.length > 500) {
    setLearnerProfileMessage("Enter your goals using no more than 500 characters.", true);
    learnerGoalsInput.focus();
    return;
  }
  const subjectList = subjectsInput.value.split(",").map((subject) => subject.trim()).filter(Boolean);
  if (subjectList.length > 25 || subjectList.some((subject) => subject.length > 80)) {
    setLearnerProfileMessage("Enter up to 25 subjects, with no more than 80 characters each.", true);
    subjectsInput.focus();
    return;
  }
  const profile = normalizeStudentProfile({
    ...activeLearnerProfile,
    student_id: activeLearnerProfile?.student_id || newStudentId(),
    display_name: studentDisplayNameInput.value.trim(),
    class_level: educationLevel,
    education_level: educationLevel,
    board: educationBoardInput.value,
    academic_session: academicSessionInput.value,
    stream: streamInput.value,
    subjects: subjectList,
    preferred_language: preferredLanguageInput.value,
    learning_preferences: learningPreferencesInput.value,
    goals,
  }, activeUser);
  try {
    localStorage.setItem(learnerProfileStorageKey(activeUser.id), JSON.stringify(profile));
  } catch (error) {
    setLearnerProfileMessage(`Your profile could not be saved in this browser. ${error.message}`, true);
    return;
  }
  activeLearnerProfile = profile;
  learnerProfileScreen.hidden = true;
  if (editingLearnerProfile) {
    appShell.hidden = false;
    updateLearnerProfileSummary();
  } else {
    openAuthenticatedWorkspace();
  }
}

function setLoginMessage(message, isError = false) {
  loginMessage.textContent = message;
  loginMessage.classList.toggle("error", isError);
}

function loadGoogleIdentity() {
  return new Promise((resolve, reject) => {
    if (window.google?.accounts?.id) {
      resolve();
      return;
    }
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = resolve;
    script.onerror = () => reject(new Error("Google sign-in could not be loaded."));
    document.head.append(script);
  });
}

async function verifyGoogleCredential(credential) {
  const response = await fetch(AUTH_VERIFY_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ credential }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload.error || `Google sign-in failed (HTTP ${response.status}).`);
    error.status = response.status;
    throw error;
  }
  if (!payload.user || typeof payload.user.id !== "string" ||
      typeof payload.user.email !== "string" || typeof payload.user.name !== "string") {
    throw new Error("Google sign-in returned an invalid user profile.");
  }
  return payload.user;
}

function activateUser(user, credential) {
  try {
    sessionStorage.setItem(GOOGLE_TOKEN_KEY, credential);
  } catch (error) {
    setLoginMessage(`Your browser could not keep this sign-in for the current tab. ${error.message}`, true);
    return;
  }
  activeUser = user;
  signedInUser.textContent = user.name;
  signedInUser.title = user.email;
  try {
    activeLearnerProfile = loadLearnerProfile(user.id);
  } catch (error) {
    activeLearnerProfile = null;
    showLearnerProfileScreen({
      message: `Your saved learning profile could not be loaded. Please enter it again. ${error.message}`,
    });
    return;
  }
  if (!activeLearnerProfile) {
    showLearnerProfileScreen();
    return;
  }
  loginScreen.hidden = true;
  openAuthenticatedWorkspace();
}

async function handleGoogleCredential(response) {
  if (typeof response?.credential !== "string" || !response.credential) {
    setLoginMessage("Google did not return a sign-in credential. Please try again.", true);
    return;
  }
  setLoginMessage("Verifying your Google account…");
  try {
    const user = await verifyGoogleCredential(response.credential);
    activateUser(user, response.credential);
  } catch (error) {
    setLoginMessage(error.message, true);
  }
}

async function initializeGoogleSignIn() {
  try {
    const configResponse = await fetch(AUTH_CONFIG_URL);
    const config = await configResponse.json().catch(() => ({}));
    if (!configResponse.ok) {
      throw new Error(config.error || `Google sign-in configuration failed (HTTP ${configResponse.status}).`);
    }
    if (typeof config.google_client_id !== "string" || !config.google_client_id.trim()) {
      throw new Error("Google sign-in is not configured on the AI service yet.");
    }
    await loadGoogleIdentity();
    window.google.accounts.id.initialize({
      client_id: config.google_client_id,
      callback: handleGoogleCredential,
      auto_select: false,
      cancel_on_tap_outside: false,
    });
    window.google.accounts.id.renderButton(googleSignInButton, {
      theme: "outline",
      size: "large",
      shape: "pill",
      text: "continue_with",
      width: Math.min(320, Math.floor(googleSignInButton.clientWidth)),
    });
    const credential = sessionStorage.getItem(GOOGLE_TOKEN_KEY);
    if (!credential) {
      setLoginMessage("Your conversations are saved separately for each Google account.");
      return;
    }
    setLoginMessage("Restoring your sign-in…");
    try {
      const user = await verifyGoogleCredential(credential);
      activateUser(user, credential);
    } catch (error) {
      if (error.status === 401) sessionStorage.removeItem(GOOGLE_TOKEN_KEY);
      setLoginMessage(`${error.message} Please sign in with Google.`, true);
    }
  } catch (error) {
    setLoginMessage(error.message, true);
  }
}

function signOut(message) {
  sessionStorage.removeItem(GOOGLE_TOKEN_KEY);
  if (window.google?.accounts?.id) window.google.accounts.id.disableAutoSelect();
  activeUser = null;
  activeLearnerProfile = null;
  activeConversation = null;
  conversations = [];
  window.GyanbandhuModules?.reset();
  signedInUser.textContent = "";
  signedInUser.removeAttribute("title");
  appShell.hidden = true;
  learnerProfileScreen.hidden = true;
  loginScreen.hidden = false;
  setLoginMessage(message);
}

learnerProfileForm.addEventListener("submit", saveLearnerProfile);
cancelLearnerProfileButton.addEventListener("click", () => {
  if (!editingLearnerProfile) return;
  learnerProfileScreen.hidden = true;
  appShell.hidden = false;
});
document.querySelector("#profileSignOutButton").addEventListener("click", () => signOut("You have signed out."));
document.querySelector("#editLearnerProfile").addEventListener("click", () => {
  showLearnerProfileScreen({ editing: true });
});

function start() {
  setConnection(false);
  initializeGoogleSignIn();
}

start();
