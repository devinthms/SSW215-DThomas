const filterInput = document.getElementById("filter-input");
const projectCount = document.getElementById("project-count");
let projectCards = Array.from(document.querySelectorAll(".projects-grid .card"));
const projectsGrid = document.querySelector(".projects-grid");
const createProjectForm = document.getElementById("create-project-form");
const newTitleInput = document.getElementById("new-title");
const smartCreateForm = document.getElementById("smart-create-form");
const smartNotesInput = document.getElementById("smart-notes");
const smartCreateStatus = document.getElementById("smart-create-status");
const githubImportForm = document.getElementById("github-import-form");
const githubImportStatus = document.getElementById("github-import-status");
const githubDraftPanel = document.getElementById("github-draft-panel");
const draftFeedback = document.getElementById("draft-feedback");
const sendDraftFeedbackButton = document.getElementById("send-draft-feedback");
const sendBlindDraftFeedbackButton = document.getElementById("send-blind-draft-feedback");
const approveGithubDraftButton = document.getElementById("approve-github-draft");
let githubDraftSessionId = null;

function filterProjects() {
  const query = filterInput.value.trim().toLowerCase();
  let visibleCount = 0;
  const visibleTitles = [];

  projectCards.forEach((card) => {
    const cardText = card.textContent.toLowerCase();
    const matches = cardText.includes(query);
    // hand-edited by DT
    card.classList.toggle("hidden", !matches);

    if (matches) {
      visibleCount += 1;
      visibleTitles.push(card.querySelector(".card-title").textContent.trim());
    }
  });

  projectCount.textContent = `Showing ${visibleCount} of ${projectCards.length} projects`;
  console.log(visibleTitles);
}

filterInput.addEventListener("input", filterProjects);
filterProjects();

function appendProjectCard(project) {
  const card = document.createElement("article");
  card.className = "card";
  card.dataset.projectId = String(project.id);

  const title = document.createElement("h3");
  title.className = "card-title";
  title.textContent = project.title;
  card.append(title);

  const summary = document.createElement("p");
  summary.textContent = project.summary || project.description;
  card.append(summary);

  if (project.technologies) {
    const technologies = document.createElement("p");
    technologies.textContent = `Technologies: ${project.technologies}`;
    card.append(technologies);
  }

  if (project.difficulty) {
    const difficulty = document.createElement("p");
    difficulty.textContent = `Difficulty: ${project.difficulty}`;
    card.append(difficulty);
  }

  if (project.likes > 10) {
    const trendingBadge = document.createElement("p");
    trendingBadge.className = "trending-badge";
    trendingBadge.textContent = "Trending";
    card.append(trendingBadge);
  }

  const likes = document.createElement("p");
  likes.append("Likes: ");
  const likeCount = document.createElement("span");
  likeCount.className = "like-count";
  likeCount.textContent = String(project.likes);
  likes.append(likeCount);
  card.append(likes);

  const upvoteButton = document.createElement("button");
  upvoteButton.className = "upvote-btn";
  upvoteButton.type = "button";
  upvoteButton.textContent = "Upvote";
  card.append(upvoteButton);

  projectsGrid.append(card);
  projectCards.push(card);
  filterProjects();
}

projectsGrid.addEventListener("click", async (event) => {
  const button = event.target.closest(".upvote-btn");
  if (!button || button.disabled) {
    return;
  }

  const card = button.closest(".card");
  if (!card) {
    return;
  }

  button.disabled = true;
  try {
    const response = await fetch(
      `/api/projects/${card.dataset.projectId}/upvote`,
      { method: "POST" }
    );
    if (!response.ok) {
      throw new Error(`Upvote failed with status ${response.status}`);
    }

    const data = await response.json();
    if (!Number.isInteger(data.likes)) {
      throw new Error("Upvote response did not contain a valid likes count");
    }

    card.querySelector(".like-count").textContent = String(data.likes);
  } catch (error) {
    console.error("Unable to upvote project:", error);
  } finally {
    button.disabled = false;
  }
});

createProjectForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const submitButton = createProjectForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  try {
    const response = await fetch("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: newTitleInput.value }),
    });
    if (!response.ok) {
      throw new Error(`Project creation failed with status ${response.status}`);
    }

    const project = await response.json();
    if (
      !Number.isInteger(project.id) ||
      typeof project.title !== "string" ||
      typeof project.description !== "string" ||
      !Number.isInteger(project.likes)
    ) {
      throw new Error("Project creation response did not contain a valid project");
    }

    appendProjectCard(project);
    newTitleInput.value = "";
  } catch (error) {
    console.error("Unable to create project:", error);
  } finally {
    submitButton.disabled = false;
  }
});

smartCreateForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const submitButton = smartCreateForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  smartCreateStatus.textContent = "";
  try {
    const response = await fetch("/api/projects/smart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes: smartNotesInput.value }),
    });
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.error || `Smart create failed with status ${response.status}`);
    }

    const project = await response.json();
    if (
      !Number.isInteger(project.id) ||
      typeof project.title !== "string" ||
      typeof project.description !== "string" ||
      typeof project.summary !== "string" ||
      typeof project.technologies !== "string" ||
      !Number.isInteger(project.likes)
    ) {
      throw new Error("Smart create response did not contain a valid project");
    }

    appendProjectCard(project);
    smartNotesInput.value = "";
    smartCreateStatus.textContent = `Created ${project.title}.`;
  } catch (error) {
    console.error("Unable to smart-create project:", error);
    smartCreateStatus.textContent = error.message;
  } finally {
    submitButton.disabled = false;
  }
});

function showGithubDraft(draft) {
  document.getElementById("draft-title").textContent = draft.title;
  document.getElementById("draft-summary").textContent = draft.summary;
  document.getElementById("draft-technologies").textContent =
    draft.technologies.join(", ");
  document.getElementById("draft-difficulty").textContent = draft.difficulty;
  githubDraftPanel.classList.remove("hidden");
}

githubImportForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submitButton = githubImportForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  githubImportStatus.textContent = "";
  githubDraftPanel.classList.add("hidden");
  githubDraftSessionId = null;

  try {
    const response = await fetch("/api/projects/git-start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        owner: document.getElementById("repo-owner").value,
        repo: document.getElementById("repo-name").value,
      }),
    });
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.error || `GitHub import failed with status ${response.status}`);
    }

    const data = await response.json();
    if (!data.session_id || !data.draft) {
      throw new Error("GitHub import response did not contain a valid draft");
    }

    githubDraftSessionId = data.session_id;
    showGithubDraft(data.draft);
    githubImportStatus.textContent = "Review the draft before saving it.";
  } catch (error) {
    console.error("Unable to fetch GitHub project draft:", error);
    githubImportStatus.textContent = error.message;
  } finally {
    submitButton.disabled = false;
  }
});

sendDraftFeedbackButton.addEventListener("click", async () => {
  if (!githubDraftSessionId) {
    return;
  }

  sendDraftFeedbackButton.disabled = true;
  githubImportStatus.textContent = "";
  try {
    const response = await fetch("/api/projects/git-refine", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: githubDraftSessionId,
        feedback: draftFeedback.value,
      }),
    });
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.error || `Draft update failed with status ${response.status}`);
    }

    const data = await response.json();
    if (
      typeof data.title !== "string" ||
      typeof data.summary !== "string" ||
      !Array.isArray(data.technologies) ||
      typeof data.difficulty !== "string"
    ) {
      throw new Error("Draft update response did not contain a valid draft");
    }

    showGithubDraft(data);
    draftFeedback.value = "";
    githubImportStatus.textContent = "Draft updated.";
  } catch (error) {
    console.error("Unable to update GitHub project draft:", error);
    githubImportStatus.textContent = error.message;
  } finally {
    sendDraftFeedbackButton.disabled = false;
  }
});

sendBlindDraftFeedbackButton.addEventListener("click", async () => {
  if (!githubDraftSessionId) {
    return;
  }

  sendBlindDraftFeedbackButton.disabled = true;
  githubImportStatus.textContent = "";
  try {
    const response = await fetch("/api/projects/git-refine-blind", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: githubDraftSessionId,
        feedback: draftFeedback.value,
      }),
    });
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.error || `Blind draft update failed with status ${response.status}`);
    }

    const data = await response.json();
    if (
      typeof data.title !== "string" ||
      typeof data.summary !== "string" ||
      !Array.isArray(data.technologies) ||
      typeof data.difficulty !== "string"
    ) {
      throw new Error("Blind draft response did not contain a valid draft");
    }

    showGithubDraft(data);
    githubImportStatus.textContent =
      "Blind refinement shown for display only; the stored draft is unchanged.";
  } catch (error) {
    console.error("Unable to blind-refine GitHub project draft:", error);
    githubImportStatus.textContent = error.message;
  } finally {
    sendBlindDraftFeedbackButton.disabled = false;
  }
});

approveGithubDraftButton.addEventListener("click", async () => {
  if (!githubDraftSessionId) {
    return;
  }

  approveGithubDraftButton.disabled = true;
  githubImportStatus.textContent = "";
  try {
    const response = await fetch("/api/projects/git-commit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: githubDraftSessionId }),
    });
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.error || `Project save failed with status ${response.status}`);
    }

    const data = await response.json();
    appendProjectCard(data);
    githubDraftSessionId = null;
    githubDraftPanel.classList.add("hidden");
    githubImportStatus.textContent = `Saved ${data.title}.`;
  } catch (error) {
    console.error("Unable to save GitHub project draft:", error);
    githubImportStatus.textContent = error.message;
  } finally {
    approveGithubDraftButton.disabled = false;
  }
});
