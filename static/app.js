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

let activeConversation = null;
let conversations = [];
let apiKey = "";
let activeModel = "openai/gpt-4o-mini";

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(result.error || `Request failed (${response.status}).`);
  }
  return result;
}

function setConnection(configured) {
  const label = configured ? "AI ready" : "Add your AI key";
  keyStatus.textContent = label;
  connectionStatus.textContent = configured ? "Your AI key is ready in this tab" : "Add your OpenRouter key in Settings";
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

function appendMessage(role, content, safeHtml = null) {
  const row = document.createElement("article");
  row.className = `message-row ${role}`;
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
  if (safeHtml !== null) body.innerHTML = safeHtml;
  else body.textContent = content;
  bubble.append(body);
  row.append(bubble);
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
  return row;
}

function resetMessages() {
  messages.replaceChildren();
}

async function refreshConversations() {
  const result = await api("/api/conversations");
  conversations = result.conversations;
  renderConversations();
}

async function openConversation(conversationId) {
  activeConversation = conversationId;
  const result = await api(`/api/conversations/${encodeURIComponent(conversationId)}/messages`);
  resetMessages();
  if (!result.messages.length) {
    renderWelcome();
  } else {
    result.messages.forEach((message) => {
      appendMessage(message.role, message.content, message.html ?? null);
    });
  }
  renderConversations();
  showView("tutor");
}

function renderWelcome() {
  const card = document.createElement("div");
  card.className = "welcome-card";
  card.innerHTML = '<div class="welcome-spark">✦</div><p class="eyebrow">A LITTLE CURIOSITY GOES A LONG WAY</p><h3>What would you like to learn today?</h3><p>Ask a question, explore an idea, or work through a problem together.</p>';
  messages.append(card);
}

async function createConversation() {
  const result = await api("/api/conversations", { method: "POST", body: "{}" });
  await refreshConversations();
  await openConversation(result.conversation_id);
  promptInput.focus();
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const prompt = promptInput.value.trim();
  if (!prompt || !activeConversation || sendButton.disabled) return;

  promptInput.value = "";
  appendMessage("user", prompt);
  const pending = appendMessage("assistant", "Thinking…");
  pending.classList.add("thinking");
  sendButton.disabled = true;
  try {
    const result = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        conversation_id: activeConversation,
        prompt,
        subject: subjectInput.value,
        depth: depthInput.value,
        api_key: apiKey,
        model: activeModel,
      }),
    });
    pending.remove();
    appendMessage("assistant", result.answer, result.html);
    await refreshConversations();
  } catch (error) {
    pending.remove();
    appendMessage("assistant", `I couldn't complete that request. ${error.message}`);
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
document.querySelector("#newConversation").addEventListener("click", () => {
  createConversation().catch((error) => {
    connectionStatus.textContent = error.message;
  });
});
tutorNav.addEventListener("click", () => showView("tutor"));
settingsNav.addEventListener("click", () => showView("settings"));
document.querySelector("#openSettings").addEventListener("click", () => showView("settings"));

settingsForm.addEventListener("submit", async (event) => {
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
  setConnection(Boolean(apiKey));
  settingsMessage.textContent = "Saved in this browser tab only; refresh or close the tab to clear the key.";
});

document.querySelector("#clearKey").addEventListener("click", async () => {
  apiKey = "";
  apiKeyInput.value = "";
  setConnection(false);
  settingsMessage.classList.remove("error");
  settingsMessage.textContent = "The key was cleared from this browser tab.";
});

async function start() {
  try {
    const settings = await api("/api/settings");
    activeModel = settings.model;
    modelInput.value = activeModel;
    setConnection(false);
    await refreshConversations();
    if (conversations.length) await openConversation(conversations[0].id);
    else await createConversation();
  } catch (error) {
    connectionStatus.textContent = error.message;
  }
}

start();
