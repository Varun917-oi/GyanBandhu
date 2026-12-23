const API_URL = "https://openrouter.ai/api/v1/chat/completions";
const CONVERSATIONS_KEY = "gyanbandhu.conversations.v1";
const MODEL_KEY = "gyanbandhu.model.v1";

const conversationList = document.querySelector("#conversationList");
const conversationSearch = document.querySelector("#conversationSearch");
const messages = document.querySelector("#messages");
const chatForm = document.querySelector("#chatForm");
const promptInput = document.querySelector("#promptInput");
const sendButton = document.querySelector("#sendButton");
const subjectInput = document.querySelector("#subjectInput");
const depthInput = document.querySelector("#depthInput");
const settingsForm = document.querySelector("#settingsForm");
const apiKeyInput = document.querySelector("#apiKeyInput");
const modelInput = document.querySelector("#modelInput");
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
let apiKey = "";
let activeModel = "openai/gpt-4o-mini";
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
  keyStatus.textContent = configured ? "AI ready" : "Add your AI key";
  connectionStatus.textContent = configured
    ? "Your key is ready in this tab"
    : "Add your OpenRouter key in Settings";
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

function systemPrompt() {
  const depthGuidance = {
    Auto: "Choose an appropriate concise or detailed answer based on the question.",
    Quick: "Answer directly and concisely, with only the context needed for correctness.",
    Standard: "Give a balanced explanation with enough context to be useful.",
    Detailed: "Give a thorough, clearly organized explanation when useful.",
  };
  return [
    "You are GYANBANDHU, a helpful, accurate learning companion.",
    "Be clear and relevant. Never invent facts or claim exact syllabus alignment without evidence.",
    "Do not reveal hidden chain-of-thought. Give useful conclusions and verifiable steps.",
    `Selected subject: ${subjectInput.value}. Infer the subject when Auto Detect is selected.`,
    `Answer depth: ${depthInput.value}. ${depthGuidance[depthInput.value] || depthGuidance.Standard}`,
  ].join("\n");
}

async function requestAnswer(conversation) {
  const messagesForModel = [
    { role: "system", content: systemPrompt() },
    ...conversation.messages.slice(-24).map(({ role, content }) => ({ role, content })),
  ];
  const response = await fetch(API_URL, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
      "HTTP-Referer": window.location.origin,
      "X-Title": "GYANBANDHU",
    },
    body: JSON.stringify({
      model: activeModel,
      messages: messagesForModel,
      temperature: 0.7,
      max_tokens: 1200,
    }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      throw new Error("OpenRouter rejected this API key or model access.");
    }
    if (response.status === 429) {
      throw new Error("OpenRouter rate limit or account quota reached.");
    }
    const detail = typeof payload.error?.message === "string" ? payload.error.message : "";
    throw new Error(detail || `OpenRouter request failed (HTTP ${response.status}).`);
  }
  let answer = payload.choices?.[0]?.message?.content;
  if (Array.isArray(answer)) {
    answer = answer.filter((part) => typeof part?.text === "string").map((part) => part.text).join("");
  }
  if (typeof answer !== "string" || !answer.trim()) {
    throw new Error("OpenRouter returned an empty or invalid response.");
  }
  return answer;
}

function persistModel() {
  try {
    localStorage.setItem(MODEL_KEY, activeModel);
  } catch (error) {
    settingsMessage.textContent = `Model choice could not be saved in this browser. ${error.message}`;
  }
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const prompt = promptInput.value.trim();
  const conversation = currentConversation();
  if (!prompt || !conversation || sendButton.disabled) return;
  if (!apiKey) {
    showView("settings");
    settingsMessage.classList.add("error");
    settingsMessage.textContent = "Add your own OpenRouter API key before sending a question.";
    apiKeyInput.focus();
    return;
  }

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

settingsForm.addEventListener("submit", (event) => {
  event.preventDefault();
  settingsMessage.classList.remove("error");
  const nextKey = apiKeyInput.value.trim();
  const nextModel = modelInput.value.trim();
  if (nextKey && (!/^[\x00-\x7F]+$/.test(nextKey) || nextKey.length > 512)) {
    settingsMessage.classList.add("error");
    settingsMessage.textContent = "Enter a valid ASCII API key.";
    return;
  }
  if (!nextModel || nextModel.length > 128) {
    settingsMessage.classList.add("error");
    settingsMessage.textContent = "Model ID must be 1–128 characters.";
    return;
  }
  if (nextKey) apiKey = nextKey;
  activeModel = nextModel;
  apiKeyInput.value = "";
  persistModel();
  setConnection(Boolean(apiKey));
  settingsMessage.textContent = "Your key is held in this tab only and sent directly to OpenRouter.";
});

document.querySelector("#clearKey").addEventListener("click", () => {
  apiKey = "";
  apiKeyInput.value = "";
  setConnection(false);
  settingsMessage.classList.remove("error");
  settingsMessage.textContent = "The key was cleared from this browser tab.";
});

function start() {
  try {
    conversations = loadConversations();
    activeModel = localStorage.getItem(MODEL_KEY) || activeModel;
  } catch (error) {
    storageAvailable = false;
    railNote.textContent = `Saved history could not be loaded. New chats will stay in memory only. ${error.message}`;
  }
  modelInput.value = activeModel;
  setConnection(false);
  if (conversations.length) {
    conversations.sort((left, right) => right.updated.localeCompare(left.updated));
    renderConversations();
    openConversation(conversations[0].id);
  } else {
    createConversation();
  }
}

start();
