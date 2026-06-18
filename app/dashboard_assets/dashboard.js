const STAGES = [
  "Queued assessment",
  "Running architecture and cloud readiness in parallel",
  "Collecting output artifacts",
  "Rendering PDF and JSON results",
  "Finalizing summary",
];

const STAGE_DURATIONS_MS = [1000, 3000, 2000, 3000, 1000];

const MOCK_OUTPUT = {
  pdfUrl: "/dashboard-output/ride-sharing-app_architecture.pdf",
  jsonData: {
    app_name: "ride-sharing-app",
    summary: {
      overall_status: "UPGRADES_REQUIRED",
      summary:
        "Migration can proceed with confidence, but selected platform and runtime dependencies require upgrades to fully align with target cloud standards.",
      blockers: [],
      upgrades_required: [
        "infra-config: React",
        "notification-service: JavaScript",
        "notification-service: Node.js",
        "ride-service: Java",
        "ride-service: AWS",
        "user-service: AWS",
      ],
      modernization_recommendations: [
        "Sequence upgrades by risk and blast radius, prioritizing runtime/platform dependencies before framework refinements.",
        "Execute targeted compatibility testing for upgraded components prior to production cutover.",
      ],
    },
  },
};

const state = {
  loading: false,
  progressTimer: null,
};

const el = {
  teamName: document.getElementById("team-name"),
  runButton: document.getElementById("run-full-report"),
  confidenceScore: document.getElementById("confidence-score"),
  validationStatus: document.getElementById("validation-status"),
  actionStatus: document.getElementById("action-status"),
  emptyState: document.getElementById("empty-state"),
  progressBar: document.getElementById("progress-bar"),
  stageChecklist: document.getElementById("stage-checklist"),
  summarySection: document.getElementById("summary-section"),
  reposSection: document.getElementById("repos-section"),
  confidenceRationale: document.getElementById("confidence-rationale"),
  pdfViewer: document.getElementById("pdf-viewer"),
  pdfFallback: document.getElementById("pdf-fallback"),
  jsonPreview: document.getElementById("json-preview"),
  jsonFallback: document.getElementById("json-fallback"),
  errorSection: document.getElementById("error-section"),
  errorMessage: document.getElementById("error-message"),
};

function setLoading(isLoading) {
  state.loading = isLoading;
  el.runButton.disabled = isLoading;
  el.teamName.disabled = isLoading;
}

function setError(message) {
  el.errorSection.classList.remove("hidden");
  el.errorMessage.textContent = message;
  el.actionStatus.textContent = "Full report failed.";
}

function clearError() {
  el.errorSection.classList.add("hidden");
  el.errorMessage.textContent = "";
}

function resetMockView() {
  clearError();
  el.emptyState.classList.remove("hidden");
  el.summarySection.classList.add("hidden");
  el.reposSection.classList.add("hidden");
  el.progressBar.style.width = "0%";
  el.stageChecklist.innerHTML = "";
  el.pdfViewer.classList.add("hidden");
  el.pdfViewer.removeAttribute("src");
  el.pdfFallback.classList.add("hidden");
  el.jsonPreview.textContent = "";
  el.jsonFallback.classList.add("hidden");
}

function renderStages(completedCount) {
  el.stageChecklist.innerHTML = STAGES.map((stage, index) => {
    const done = index < completedCount;
    return `<li class="${done ? "done" : ""}">${done ? "[x]" : "[ ]"} ${stage}</li>`;
  }).join("");
}

function renderMockResults() {
  if (MOCK_OUTPUT.pdfUrl) {
    el.pdfViewer.src = MOCK_OUTPUT.pdfUrl;
    el.pdfViewer.classList.remove("hidden");
    el.pdfFallback.classList.add("hidden");
  } else {
    el.pdfViewer.classList.add("hidden");
    el.pdfFallback.classList.remove("hidden");
  }

  if (MOCK_OUTPUT.jsonData) {
    el.jsonPreview.textContent = JSON.stringify(MOCK_OUTPUT.jsonData, null, 2);
    el.jsonFallback.classList.add("hidden");
  } else {
    el.jsonPreview.textContent = "";
    el.jsonFallback.classList.remove("hidden");
  }

  el.confidenceScore.textContent = "80";
  el.confidenceRationale.textContent =
    "Confidence is set at 80 based on stable baseline architecture and deployment readiness, while acknowledging that targeted dependency and platform upgrades are required for full production-grade cloud alignment.";

  el.emptyState.classList.add("hidden");
  el.summarySection.classList.remove("hidden");
  el.reposSection.classList.remove("hidden");
}

function runMockProgress() {
  return new Promise((resolve, reject) => {
    const totalMs = STAGE_DURATIONS_MS.reduce((sum, ms) => sum + ms, 0);
    const tickMs = 100;
    let elapsed = 0;

    el.actionStatus.textContent = "Queued assessment.";
    renderStages(0);

    state.progressTimer = setInterval(async () => {
      elapsed += tickMs;
      const progress = Math.min(100, Math.round((elapsed / totalMs) * 100));
      el.progressBar.style.width = `${progress}%`;

      const completedStages = STAGE_DURATIONS_MS.reduce((count, durationMs, index) => {
        const boundary = STAGE_DURATIONS_MS.slice(0, index + 1).reduce((sum, ms) => sum + ms, 0);
        return elapsed >= boundary ? count + 1 : count;
      }, 0);
      renderStages(completedStages);

      const firstBoundary = STAGE_DURATIONS_MS[0];
      const secondBoundary = firstBoundary + STAGE_DURATIONS_MS[1];
      const thirdBoundary = secondBoundary + STAGE_DURATIONS_MS[2];
      const fourthBoundary = thirdBoundary + STAGE_DURATIONS_MS[3];

      if (elapsed < firstBoundary) {
        el.actionStatus.textContent = "Queued assessment.";
      } else if (elapsed < secondBoundary) {
        el.actionStatus.textContent = "Running architecture and cloud readiness in parallel.";
      } else if (elapsed < thirdBoundary) {
        el.actionStatus.textContent = "Collecting output artifacts.";
      } else if (elapsed < fourthBoundary) {
        el.actionStatus.textContent = "Rendering PDF and JSON results.";
      } else {
        el.actionStatus.textContent = "Finalizing summary.";
      }

      if (elapsed < totalMs) {
        return;
      }

      clearInterval(state.progressTimer);
      state.progressTimer = null;

      try {
        renderMockResults();
        el.actionStatus.textContent = "Mock report complete.";
        resolve();
      } catch (error) {
        reject(error);
      }
    }, tickMs);
  });
}

async function startRun() {
  const teamName = el.teamName.value.trim();
  if (!teamName) {
    el.validationStatus.textContent = "Team name is required.";
    return;
  }

  resetMockView();
  setLoading(true);
  el.validationStatus.textContent = "Input validated.";

  try {
    await runMockProgress();
  } catch (error) {
    const message = error && error.message ? error.message : String(error);
    setError(message);
  } finally {
    setLoading(false);
  }
}

el.runButton.addEventListener("click", startRun);
renderStages(0);
