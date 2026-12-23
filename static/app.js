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

function appendMessage(role, content, isError = false) {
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
  body.textContent = content;
  bubble.append(body);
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
  conversation.messages.forEach((message) => appendMessage(message.role, message.content));
}

function openConversation(conversationId) {
  activeConversation = conversationId;
  const conversation = conversations.find((item) => item.id === conversationId);
  if (!conversation) {
    connectionStatus.textContent = "That conversation is not available in this browser.";
    return;
  }
  renderMessages(conversation);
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

async function requestAnswer(conversation) {
  const recentMessages = conversation.messages.slice(-25);
  const latestMessage = recentMessages[recentMessages.length - 1];
  const history = recentMessages.slice(0, -1);
  const response = await fetch(API_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      prompt: latestMessage.content,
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
  return payload.answer;
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const prompt = promptInput.value.trim();
  const conversation = currentConversation();
  if (!prompt || !conversation || sendButton.disabled) return;

  promptInput.value = "";
  conversation.messages.push({ role: "user", content: prompt });
  if (conversation.title === "New conversation") conversation.title = prompt.slice(0, 55);
  conversation.updated = new Date().toISOString();
  saveConversations();
  renderMessages(conversation);
  const pending = appendMessage("assistant", "Thinking…");
  pending.classList.add("thinking");
  sendButton.disabled = true;
  try {
    const answer = await requestAnswer(conversation);
    conversation.messages.push({ role: "assistant", content: answer });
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
