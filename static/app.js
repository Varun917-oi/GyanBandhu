const API_BASE_URL = (window.GYANBANDHU_API_BASE_URL || window.location.origin).replace(/\/+$/, "");
const API_URL = `${API_BASE_URL}/api/chat`;
const STATUS_URL = `${API_BASE_URL}/api/status`;
const CONVERSATIONS_KEY = "gyanbandhu.conversations.v1";

const conversationList = document.querySelector("#conversationList");
const conversationSearch = document.querySelector("#conversationSearch");
const messages = document.querySelector("#messages");
const chatForm = document.querySelector("#chatForm");
const promptInput = document.querySelector("#promptInput");
const sendButton = document.querySelector("#sendButton");
const subjectInput = document.querySelector("#subjectInput");
const depthInput = document.querySelector("#depthInput");
const settingsMessage = document.querySelector("#settingsMessage");
const tutorView = document.querySelector("#tutorView");
const settingsView = document.querySelector("#settingsView");
const tutorNav = document.querySelector("#tutorNav");
const settingsNav = document.querySelector("#settingsNav");
const connectionStatus = document.querySelector("#connectionStatus");
const keyStatus = document.querySelector("#keyStatus");
const railNote = document.querySelector(".rail-note");

let activeConversation = null;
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

function loadConversations() {
  const stored = localStorage.getItem(CONVERSATIONS_KEY);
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
  if (!storageAvailable) return false;
  try {
    localStorage.setItem(CONVERSATIONS_KEY, JSON.stringify(conversations));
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
  tutorView.hidden = isSettings;
  settingsView.hidden = !isSettings;
  tutorNav.classList.toggle("active", !isSettings);
  settingsNav.classList.toggle("active", isSettings);
  document.querySelector("#pageTitle").textContent = isSettings ? "Settings" : "AI Tutor";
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
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      prompt: promptOverride || latestMessage.content,
      history,
      profile: { subject: subjectInput.value, depth: depthInput.value },
    }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || `AI service request failed (HTTP ${response.status}).`);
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
    appendMessage("assistant", `I couldn't complete that request. ${error.message}`, true);
  } finally {
    sendButton.disabled = false;
    promptInput.focus();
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
tutorNav.addEventListener("click", () => showView("tutor"));
settingsNav.addEventListener("click", () => showView("settings"));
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

function start() {
  try {
    conversations = loadConversations();
  } catch (error) {
    storageAvailable = false;
    railNote.textContent = `Saved history could not be loaded. New chats will stay in memory only. ${error.message}`;
  }
  setConnection(false);
  if (conversations.length) {
    conversations.sort((left, right) => right.updated.localeCompare(left.updated));
    renderConversations();
    openConversation(conversations[0].id);
  } else {
    createConversation();
  }
  refreshConnection();
}

start();
