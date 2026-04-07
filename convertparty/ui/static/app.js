(function () {
  const toast = document.getElementById("toast");
  const toastBody = document.getElementById("toastb");
  const toastClose = document.getElementById("toastc");
  const supportNode = document.getElementById("support-matrix");
  const body = document.body;
  const supportMatrix = supportNode ? JSON.parse(supportNode.textContent || "{}") : {};
  const panels = [...document.querySelectorAll(".opview")];
  const SIDEBAR_KEY = "convertparty_sidebar_width";
  const SIDEBAR_COLLAPSED_KEY = "convertparty_sidebar_collapsed";

  function applySidebarState() {
    if (!body) return;
    const width = window.localStorage ? window.localStorage.getItem(SIDEBAR_KEY) : "";
    const collapsed = window.localStorage ? window.localStorage.getItem(SIDEBAR_COLLAPSED_KEY) === "1" : false;
    if (width) {
      document.documentElement.style.setProperty("--sidebar-w", width);
    }
    body.classList.toggle("sidebar-collapsed", collapsed);
  }

  function setSidebarWidth(nextWidth) {
    const clamped = Math.max(11, Math.min(24, nextWidth));
    const value = `${clamped.toFixed(1)}em`;
    document.documentElement.style.setProperty("--sidebar-w", value);
    if (window.localStorage) {
      window.localStorage.setItem(SIDEBAR_KEY, value);
    }
  }

  function setActivePanel(target) {
    if (!target) return;
    for (const panel of panels) {
      panel.classList.toggle("act", panel.id === `op_${target}`);
    }
    for (const trigger of document.querySelectorAll("[data-panel-target]")) {
      trigger.classList.toggle("act", trigger.dataset.panelTarget === target);
    }
  }

  function showToast(message) {
    if (!toast || !toastBody || !message) return;
    toastBody.textContent = message;
    toast.classList.remove("hide");
    requestAnimationFrame(() => toast.classList.add("vis"));
  }

  function hideToast() {
    if (!toast) return;
    toast.classList.remove("vis");
    setTimeout(() => toast.classList.add("hide"), 180);
  }

  function extensionFor(name) {
    const dot = name.lastIndexOf(".");
    return dot === -1 ? "" : name.slice(dot + 1).toLowerCase();
  }

  function sharedOutputs(files) {
    let outputs = null;
    for (const file of files) {
      const ext = extensionFor(file.name);
      const supported = new Set(supportMatrix[ext] || []);
      outputs = outputs === null ? supported : new Set([...outputs].filter((item) => supported.has(item)));
    }
    return outputs ? [...outputs] : [];
  }

  function fillFileList(list, files) {
    if (!list) return;
    list.innerHTML = "";
    if (!files.length) {
      const item = document.createElement("li");
      item.className = "empty";
      item.textContent = "nothing staged yet.";
      list.appendChild(item);
      return;
    }
    for (const file of files) {
      const item = document.createElement("li");
      const ext = extensionFor(file.name) || "unknown";
      item.innerHTML = `<span>${file.name}</span><code>${ext}</code>`;
      list.appendChild(item);
    }
  }

  function fillOutputSelect(select, outputs) {
    if (!select) return;
    select.innerHTML = "";
    if (!outputs.length) {
      const option = document.createElement("option");
      option.value = "";
      option.textContent = "no shared output available";
      select.appendChild(option);
      select.disabled = true;
      return;
    }
    for (const output of outputs) {
      const option = document.createElement("option");
      option.value = output;
      option.textContent = output;
      select.appendChild(option);
    }
    select.disabled = false;
  }

  function updateDashboardForm() {
    const form = document.querySelector("[data-dashboard-form]");
    if (!form) return;
    const fileInput = form.querySelector("[data-file-input]");
    const fileList = form.querySelector("[data-file-list]");
    const outputSelect = form.querySelector("[data-output-select]");
    const submitButton = form.querySelector("[data-submit-button]");
    const hint = form.querySelector("[data-format-hint]");
    if (!fileInput || !outputSelect || !submitButton || !hint) return;

    const files = [...fileInput.files];
    fillFileList(fileList, files);
    const outputs = sharedOutputs(files);
    fillOutputSelect(outputSelect, outputs);
    submitButton.disabled = outputs.length === 0;
    hint.textContent = !files.length
      ? "supported outputs for the current selection will appear here automatically."
      : outputs.length
        ? `shared outputs: ${outputs.join(", ")}`
        : "these files do not share a supported output format.";
  }

  function updateTaskRow(container, task) {
    const item = container.querySelector(`[data-task-id="${task.task_id}"]`);
    if (!item) return;
    const badge = item.querySelector(".status");
    const error = item.querySelector("[data-task-error]");
    const result = item.querySelector("[data-task-result]");
    const primary = item.querySelector("[data-task-primary]");
    const lead = item.querySelector("[data-task-lead]");
    const state = item.querySelector("[data-task-state]");
    if (badge) {
      badge.textContent = task.status;
      badge.className = `status status-${task.status}`;
    }
    if (error) {
      error.textContent = task.error || "";
      error.classList.toggle("hidden", !task.error);
    }
    if (result) {
      if (task.result_id) {
        result.href = `/results/${task.result_id}`;
        result.textContent = `download ${task.output_filename}`;
        result.classList.remove("hidden");
      } else {
        result.removeAttribute("href");
        result.textContent = "";
        result.classList.add("hidden");
      }
    }
    if (primary) {
      primary.textContent = task.output_filename || task.source_name;
      primary.href = task.result_id ? `/results/${task.result_id}` : "#op_queue";
    }
    if (lead) {
      lead.textContent = task.result_id ? "-txt-" : task.status === "failed" ? "-err-" : "-job-";
    }
    if (state) {
      state.textContent = task.result_id ? "ready" : task.status;
    }
  }

  async function pollJob(jobId, container) {
    try {
      const response = await fetch(`/jobs/${jobId}/status`, {
        headers: { Accept: "application/json" },
      });
      if (!response.ok) return;
      const payload = await response.json();
      for (const task of payload.tasks) {
        updateTaskRow(container, task);
      }
      if (payload.is_complete) {
        showToast("job complete");
        const downloadUrl = payload.download_url || "";
        if (downloadUrl && !container.dataset.downloaded) {
          container.dataset.downloaded = "1";
          setTimeout(() => {
            window.location.href = downloadUrl;
          }, 250);
        }
        return;
      }
      setTimeout(() => pollJob(jobId, container), 1200);
    } catch (_err) {
      setTimeout(() => pollJob(jobId, container), 2500);
    }
  }

  if (toastClose) {
    toastClose.addEventListener("click", (event) => {
      event.preventDefault();
      hideToast();
    });
  }

  if (body) {
    showToast(body.dataset.flashError || body.dataset.flashInfo || "");
  }

  applySidebarState();

  for (const trigger of document.querySelectorAll("[data-panel-target]")) {
    trigger.addEventListener("click", (event) => {
      event.preventDefault();
      setActivePanel(trigger.dataset.panelTarget);
    });
  }

  const activePanel = document.querySelector(".opview.act");
  if (activePanel) {
    setActivePanel(activePanel.id.replace(/^op_/, ""));
  }

  for (const trigger of document.querySelectorAll("[data-sidebar-action]")) {
    trigger.addEventListener("click", (event) => {
      event.preventDefault();
      const action = trigger.dataset.sidebarAction;
      const currentWidth = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--sidebar-w")) || 15.5;
      if (action === "toggle") {
        const next = !body.classList.contains("sidebar-collapsed");
        body.classList.toggle("sidebar-collapsed", next);
        if (window.localStorage) {
          window.localStorage.setItem(SIDEBAR_COLLAPSED_KEY, next ? "1" : "0");
        }
      } else if (action === "wider") {
        body.classList.remove("sidebar-collapsed");
        setSidebarWidth(currentWidth + 1.5);
      } else if (action === "narrower") {
        body.classList.remove("sidebar-collapsed");
        setSidebarWidth(currentWidth - 1.5);
      } else if (action === "reset") {
        body.classList.remove("sidebar-collapsed");
        setSidebarWidth(15.5);
        if (window.localStorage) {
          window.localStorage.setItem(SIDEBAR_COLLAPSED_KEY, "0");
        }
      }
    });
  }

  const dashboardInput = document.querySelector("[data-file-input]");
  if (dashboardInput) {
    dashboardInput.addEventListener("change", updateDashboardForm);
    updateDashboardForm();
  }

  const jobPanel = document.querySelector("[data-job-id]");
  if (jobPanel) {
    const downloadUrl = jobPanel.dataset.downloadUrl || "";
    if (jobPanel.dataset.jobComplete === "1" && downloadUrl) {
      jobPanel.dataset.downloaded = "1";
      setTimeout(() => {
        window.location.href = downloadUrl;
      }, 250);
    } else {
      pollJob(jobPanel.dataset.jobId, jobPanel);
    }
  }
})();
