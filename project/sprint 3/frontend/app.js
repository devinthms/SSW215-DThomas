const titleInput = document.getElementById("session-title");
const notesInput = document.getElementById("notes-input");
const wordCount = document.getElementById("word-count");
const charLimit = document.getElementById("char-limit");
const backButton = document.getElementById("back-button");
const saveButton = document.getElementById("save-button");
const organizeButton = document.getElementById("organize-button");
const aiPreviewSection = document.querySelector(".ai-preview");
const aiSummaryInput = document.getElementById("ai-summary-input");
const aiKeyPointsInput = document.getElementById("ai-key-points-input");
const aiQuestionsInput = document.getElementById("ai-questions-input");
const aiFollowUpInput = document.getElementById("ai-follow-up-input");
const deleteButton = document.getElementById("delete-button");
const newSessionButton = document.getElementById("new-session-button");
const structuredNotes = document.getElementById("structured-notes");
const keyPoints = document.getElementById("key-points");
const questions = document.getElementById("questions");
const followUpItems = document.getElementById("follow-up-items");
const sessionCount = document.getElementById("session-count");
const editor = document.querySelector(".editor");
const progressSteps = document.querySelector(".progress-steps");
const progressBar = document.querySelector(".progress-bar");
const statusTag = document.querySelector(".status-tag");
const resultsSection = document.querySelector(".results");
const sessionsList = document.querySelector(".sessions-list");
const notesForm = document.querySelector(".notes-form");
const startSessionLink = document.querySelector(".hero .button-primary");

const sessionLimit = 2000;
const resultFields = {
  structured: structuredNotes,
  keyPoints,
  questions,
  followUp: followUpItems,
};

const messageArea = document.createElement("p");
messageArea.id = "message-area";
messageArea.classList.add("message-area", "hidden");
messageArea.setAttribute("role", "status");
notesForm.parentNode.insertBefore(messageArea, notesForm);

let sessions = [];
let currentSessionId = null;
let currentStep = 1;
let requestInFlight = false;
let aiRequestVersion = 0;
let aiRequestPending = false;
let aiRequestRawNotes = null;
let aiPreview = null;

function showMessage(message, isError = false) {
  messageArea.textContent = message;
  messageArea.classList.toggle("error", isError);
  messageArea.classList.remove("hidden");
}

function clearMessage() {
  messageArea.textContent = "";
  messageArea.classList.remove("error");
  messageArea.classList.add("hidden");
}

async function api(path, options = {}, reportErrors = true) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers ?? {}),
      },
    });
  } catch (error) {
    if (reportErrors) {
      showMessage("Cannot reach the server", true);
    }
    throw error;
  }

  console.log(`API ${path}: ${response.status}`);

  let data;
  if (response.status !== 204) {
    try {
      data = await response.json();
    } catch (error) {
      if (reportErrors) {
        showMessage("The server returned an invalid response.", true);
      }
      throw error;
    }
  } else {
    data = null;
  }

  return { status: response.status, data };
}

function sessionFromApi(session) {
  const apiOrganized = session.organized;
  let organized = null;
  if (apiOrganized && typeof apiOrganized.summary === "string" && Array.isArray(apiOrganized.key_points)) {
    organized = {
      structured: [apiOrganized.summary],
      keyPoints: apiOrganized.key_points,
      questions: Array.isArray(apiOrganized.questions) ? apiOrganized.questions : [],
      followUp: Array.isArray(apiOrganized.follow_up_items)
        ? apiOrganized.follow_up_items
        : [],
    };
  } else if (apiOrganized) {
    organized = {
      structured: Array.isArray(apiOrganized.structured) ? apiOrganized.structured : [],
      keyPoints: Array.isArray(apiOrganized.key) ? apiOrganized.key : [],
      questions: Array.isArray(apiOrganized.questions) ? apiOrganized.questions : [],
      followUp: Array.isArray(apiOrganized.follow_up_items)
        ? apiOrganized.follow_up_items
        : Array.isArray(apiOrganized.followups)
          ? apiOrganized.followups
          : [],
    };
  }

  return {
    id: session.id,
    title: session.title,
    raw: session.raw_notes,
    status: session.status,
    organized,
    updatedAt: session.updated_at,
  };
}

async function loadSessions() {
  try {
    const { status, data } = await api("/api/sessions");
    if (status === 200 && Array.isArray(data)) {
      sessions = data.map(sessionFromApi);
      renderSessions();
      return;
    }
    showMessage(data?.error ?? "Unable to load sessions.", true);
  } catch {
    return;
  }
}

function getCurrentSession() {
  return sessions.find((session) => String(session.id) === String(currentSessionId)) ?? null;
}

function updateButtonStates() {
  const session = getCurrentSession();
  backButton.disabled = requestInFlight || currentStep === 1;
  saveButton.disabled =
    requestInFlight ||
    aiRequestPending ||
    !notesInput.value.trim() ||
    notesInput.value.length > sessionLimit;
  organizeButton.disabled =
    requestInFlight ||
    aiRequestPending ||
    !notesInput.value.trim() ||
    notesInput.value.length > sessionLimit;
  deleteButton.disabled = requestInFlight || aiRequestPending || !session;
  newSessionButton.disabled = requestInFlight;
  titleInput.disabled = requestInFlight;
  notesInput.disabled = requestInFlight;
}

function setRequestInFlight(isInFlight) {
  requestInFlight = isInFlight;
  updateButtonStates();
}

function updateCounts() {
  const notes = notesInput.value;
  const words = notes.trim() ? notes.trim().split(/\s+/u).length : 0;

  wordCount.textContent = `${words} ${words === 1 ? "word" : "words"}`;
  charLimit.textContent = `${notes.length} / ${sessionLimit}`;
  charLimit.classList.toggle("over", notes.length > sessionLimit);
  updateButtonStates();
}

function updateStatus(status) {
  const label = status === "organized" ? "Organized" : status === "saved" ? "Saved" : "Draft";
  statusTag.textContent = label;
  statusTag.classList.remove("tag-draft", "tag-saved", "tag-organized");
  statusTag.classList.add(`tag-${status}`);
}

function setStep(step) {
  currentStep = Math.min(4, Math.max(1, step));
  editor.dataset.step = String(currentStep);
  progressBar.setAttribute("aria-valuenow", String(currentStep));

  progressSteps.querySelectorAll(".step").forEach((stepElement, index) => {
    const stepNumber = index + 1;
    stepElement.classList.toggle("done", stepNumber < currentStep);
    stepElement.classList.toggle("active", stepNumber === currentStep);
  });

  updateButtonStates();
}

function clearResults() {
  Object.values(resultFields).forEach((field) => {
    field.textContent = "None found";
  });
  resultsSection.classList.add("hidden");
}

function clearAIPreview() {
  aiPreview = null;
  aiSummaryInput.value = "";
  aiKeyPointsInput.value = "";
  aiQuestionsInput.value = "";
  aiFollowUpInput.value = "";
  aiPreviewSection.classList.add("hidden");
}

function invalidateAIRequest() {
  aiRequestVersion += 1;
  aiRequestPending = false;
  aiRequestRawNotes = null;
  organizeButton.textContent = "Organize with AI";
  updateButtonStates();
}

function fillResults(organized) {
  Object.entries(resultFields).forEach(([key, field]) => {
    const lines = organized[key];
    field.textContent = lines.length
      ? lines.map((line) => (key === "keyPoints" ? `- ${line}` : line)).join("\n")
      : "None found";
  });
  resultsSection.classList.remove("hidden");
}

function updateSessionCard(card, session, title, date, tag) {
  title.textContent = session.title;
  date.textContent = new Date(session.updatedAt).toLocaleDateString();
  tag.textContent = session.status === "organized" ? "Organized" : "Saved";
  tag.classList.remove("tag-draft", "tag-saved", "tag-organized");
  tag.classList.add(`tag-${session.status}`);
  card.classList.toggle("active", String(session.id) === String(currentSessionId));
}

function createSessionCard(session) {
  const card = document.createElement("li");
  card.classList.add("session-item");
  card.dataset.sessionId = session.id;
  card.tabIndex = 0;

  const title = document.createElement("h3");
  card.appendChild(title);

  const date = document.createElement("p");
  card.appendChild(date);

  const tag = document.createElement("span");
  tag.classList.add("status-tag");
  card.appendChild(tag);

  updateSessionCard(card, session, title, date, tag);
  return card;
}

function renderSessions() {
  sessionsList.replaceChildren();
  sessionCount.textContent = `${sessions.length} saved ${sessions.length === 1 ? "session" : "sessions"}`;

  if (sessions.length === 0) {
    const emptyState = document.createElement("li");
    emptyState.classList.add("empty-state");
    emptyState.textContent = "No sessions yet. Capture your first notes.";
    sessionsList.appendChild(emptyState);
    return;
  }

  sessions.forEach((session) => {
    sessionsList.appendChild(createSessionCard(session));
  });
}

function renderCurrentSession() {
  const session = getCurrentSession();
  const organized = session?.organized ?? null;

  titleInput.value = session?.title ?? "";
  notesInput.value = session?.raw ?? "";
  updateCounts();
  saveButton.textContent = session ? "Update session" : "Save session";
  updateButtonStates();
  updateStatus(session?.status ?? "draft");

  if (organized && session?.status === "organized") {
    fillResults(organized);
    setStep(4);
  } else {
    clearResults();
    setStep(session ? 2 : 1);
  }
  renderSessions();
}

function isUnchanged(session) {
  return titleInput.value.trim() === session.title && notesInput.value === session.raw;
}

function resetEditor() {
  invalidateAIRequest();
  clearAIPreview();
  clearMessage();
  currentSessionId = null;
  titleInput.value = "";
  notesInput.value = "";
  saveButton.textContent = "Save session";
  updateButtonStates();
  updateStatus("draft");
  clearResults();
  setStep(1);
  updateCounts();
  renderSessions();
  notesInput.focus();
}

function handleEditorChange() {
  updateCounts();

  const session = getCurrentSession();
  if (!session) {
    return;
  }

  const unchanged = isUnchanged(session);
  if (!unchanged) {
    setStep(2);
    updateStatus("draft");
    clearResults();
  } else {
    updateStatus(session.status);
    if (session.organized && session.status === "organized") {
      fillResults(session.organized);
    }
  }
  renderSessions();
}

function handleNotesChange() {
  const rawNotes = notesInput.value;
  let invalidated = false;
  if (aiRequestPending && rawNotes !== aiRequestRawNotes) {
    invalidateAIRequest();
    invalidated = true;
  }
  if (aiPreview && rawNotes !== aiPreview.rawNotes) {
    clearAIPreview();
    invalidated = true;
  }
  if (invalidated) {
    clearMessage();
  }
  handleEditorChange();
}

function editableOrganizedPreview() {
  if (!aiPreview) {
    return null;
  }

  const summary = aiSummaryInput.value.trim();
  const keyPoints = aiKeyPointsInput.value
    .split(/\r?\n/u)
    .map((point) => point.trim())
    .filter(Boolean);
  const questions = aiQuestionsInput.value
    .split(/\r?\n/u)
    .map((question) => question.trim())
    .filter(Boolean);
  const followUpItems = aiFollowUpInput.value
    .split(/\r?\n/u)
    .map((item) => item.trim())
    .filter(Boolean);

  if (!summary || keyPoints.length < 1 || keyPoints.length > 5) {
    showMessage("Enter a summary and between one and five key points before saving.", true);
    return undefined;
  }

  return {
    summary,
    key_points: keyPoints,
    questions,
    follow_up_items: followUpItems,
  };
}

async function saveSession() {
  const raw = notesInput.value;
  if (!raw.trim() || raw.length > sessionLimit || requestInFlight) {
    updateCounts();
    return;
  }

  const title = titleInput.value.trim() || "Untitled session";
  titleInput.value = title;
  const existingSession = getCurrentSession();
  const isEditing = existingSession !== null;
  const path = isEditing ? `/api/sessions/${existingSession.id}` : "/api/sessions";
  const method = isEditing ? "PUT" : "POST";
  const body = { title, raw_notes: raw };

  if (aiPreview) {
    if (
      aiPreview.rawNotes !== raw ||
      String(aiPreview.sessionId) !== String(currentSessionId)
    ) {
      clearAIPreview();
    } else {
      const organized = editableOrganizedPreview();
      if (!organized) {
        return;
      }
      body.organized = organized;
    }
  }

  clearMessage();
  setRequestInFlight(true);
  try {
    const { status, data } = await api(path, {
      method,
      body: JSON.stringify(body),
    });

    if (status === 400) {
      showMessage(data?.error ?? "Unable to save session.", true);
      return;
    }

    let savedSession;
    if (status === 201 && !isEditing) {
      savedSession = sessionFromApi(data);
      sessions.unshift(savedSession);
      currentSessionId = savedSession.id;
    } else if (status === 200 && isEditing) {
      savedSession = sessionFromApi(data);
      sessions = sessions.map((session) =>
        String(session.id) === String(savedSession.id) ? savedSession : session,
      );
      currentSessionId = savedSession.id;
    } else {
      showMessage(data?.error ?? "Unable to save session.", true);
      return;
    }

    titleInput.value = savedSession.title;
    notesInput.value = savedSession.raw;
    clearAIPreview();
    saveButton.textContent = "Update session";
    updateStatus(savedSession.status);
    if (savedSession.status === "organized" && savedSession.organized) {
      fillResults(savedSession.organized);
      setStep(4);
    } else {
      clearResults();
      setStep(2);
    }
    renderSessions();
    console.log(`Session "${savedSession.title}" status: ${savedSession.status}`);
  } catch {
    return;
  } finally {
    setRequestInFlight(false);
  }
}

function isOrganizedResponse(data) {
  return (
    data &&
    typeof data.summary === "string" &&
    Boolean(data.summary.trim()) &&
    Array.isArray(data.key_points) &&
    data.key_points.length >= 1 &&
    data.key_points.length <= 5 &&
    data.key_points.every((point) => typeof point === "string" && point.trim()) &&
    Array.isArray(data.questions) &&
    data.questions.every((question) => typeof question === "string" && question.trim()) &&
    Array.isArray(data.follow_up_items) &&
    data.follow_up_items.every((item) => typeof item === "string" && item.trim())
  );
}

async function organizeSession() {
  const rawNotes = notesInput.value;
  if (!rawNotes.trim() || rawNotes.length > sessionLimit || requestInFlight || aiRequestPending) {
    updateButtonStates();
    return;
  }

  clearMessage();
  const requestVersion = ++aiRequestVersion;
  const sessionId = currentSessionId;
  aiRequestPending = true;
  aiRequestRawNotes = rawNotes;
  organizeButton.textContent = "Organizing...";
  updateButtonStates();

  try {
    const { status, data } = await api("/api/ai/organize", {
      method: "POST",
      body: JSON.stringify({ raw_notes: rawNotes }),
    }, false);

    if (requestVersion !== aiRequestVersion) {
      return;
    }
    if (notesInput.value !== rawNotes || currentSessionId !== sessionId) {
      invalidateAIRequest();
      clearAIPreview();
      return;
    }

    if (status === 200) {
      if (!isOrganizedResponse(data)) {
        showMessage("The server returned invalid organized notes.", true);
        return;
      }
      aiPreview = { rawNotes, sessionId };
      aiSummaryInput.value = data.summary;
      aiKeyPointsInput.value = data.key_points.join("\n");
      aiQuestionsInput.value = data.questions.join("\n");
      aiFollowUpInput.value = data.follow_up_items.join("\n");
      aiPreviewSection.classList.remove("hidden");
    } else {
      showMessage(data?.error ?? "Unable to organize this session.", true);
    }
  } catch {
    if (requestVersion === aiRequestVersion) {
      showMessage("Unable to organize notes. Please try again.", true);
    }
    return;
  } finally {
    if (requestVersion === aiRequestVersion) {
      aiRequestPending = false;
      aiRequestRawNotes = null;
      organizeButton.textContent = "Organize with AI";
      updateButtonStates();
    }
  }
}

async function deleteSession() {
  const session = getCurrentSession();
  if (!session || requestInFlight || !window.confirm(`Delete "${session.title}"? This cannot be undone.`)) {
    return;
  }

  clearMessage();
  setRequestInFlight(true);
  try {
    const { status, data } = await api(`/api/sessions/${session.id}`, {
      method: "DELETE",
    });

    if (status === 204) {
      sessions = sessions.filter((item) => String(item.id) !== String(session.id));
      console.log(`Session "${session.title}" status: deleted`);
      resetEditor();
    } else if (status === 404) {
      showMessage(data?.error ?? "Session not found.", true);
      await loadSessions();
      if (!sessions.some((item) => String(item.id) === String(session.id))) {
        resetEditor();
      }
    } else {
      showMessage(data?.error ?? "Unable to delete this session.", true);
    }
  } catch {
    return;
  } finally {
    setRequestInFlight(false);
  }
}

function openSession(sessionId) {
  const session = sessions.find((item) => String(item.id) === String(sessionId));
  if (!session) {
    return;
  }

  invalidateAIRequest();
  clearAIPreview();
  clearMessage();
  currentSessionId = session.id;
  renderCurrentSession();
}

notesInput.addEventListener("input", handleNotesChange);
titleInput.addEventListener("input", handleEditorChange);
notesForm.addEventListener("submit", (event) => event.preventDefault());
saveButton.addEventListener("click", saveSession);
organizeButton.addEventListener("click", organizeSession);
backButton.addEventListener("click", () => {
  setStep(currentStep - 1);
});
deleteButton.addEventListener("click", deleteSession);
newSessionButton.addEventListener("click", resetEditor);
startSessionLink.addEventListener("click", (event) => {
  event.preventDefault();
  resetEditor();
  document.getElementById("workspace").scrollIntoView();
  notesInput.focus();
});

sessionsList.addEventListener("click", (event) => {
  const card = event.target.closest("li");
  if (card && sessionsList.contains(card) && card.dataset.sessionId) {
    openSession(card.dataset.sessionId);
  }
});

sessionsList.addEventListener("keydown", (event) => {
  if (event.key !== "Enter") {
    return;
  }

  const card = event.target.closest("li");
  if (card && sessionsList.contains(card) && card.dataset.sessionId) {
    event.preventDefault();
    openSession(card.dataset.sessionId);
  }
});

updateCounts();
resetEditor();
setRequestInFlight(true);
loadSessions().finally(() => setRequestInFlight(false));
