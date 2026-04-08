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
  const pendingResultDeletes = new Set();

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

  function setActivePanel(target, updateHash = true) {
    if (!target) return;
    for (const panel of panels) {
      panel.classList.toggle("act", panel.id === `op_${target}`);
    }
    for (const trigger of document.querySelectorAll("[data-panel-target]")) {
      trigger.classList.toggle("act", trigger.dataset.panelTarget === target);
    }
    if (updateHash) {
      if (window.location.hash !== `#op_${target}`) {
        window.history.replaceState(null, "", `#op_${target}`);
      }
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
      item.innerHTML = `<span class="frontpage-name">${file.name}</span><span class="frontpage-meta">${ext}</span>`;
      list.appendChild(item);
    }
  }

  function fillOutputSelect(select, outputs, hasFiles) {
    if (!select) return;
    select.innerHTML = "";
    if (!outputs.length) {
      const option = document.createElement("option");
      option.value = "";
      option.textContent = "no output files available for this file type";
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
    fillOutputSelect(outputSelect, outputs, files.length > 0);
    submitButton.disabled = outputs.length === 0;
    if (!files.length) {
      hint.textContent = "supported outputs for the current selection will appear here automatically.";
    } else if (outputs.length) {
      hint.textContent = `shared outputs: ${outputs.join(", ")}`;
    } else {
      hint.innerHTML = 'no output files available for this file type. <a href="#op_routes" data-panel-target="routes">available conversions</a>';
    }
  }

  function markResultPending(resultId, pending) {
    for (const item of document.querySelectorAll(`[data-result-id="${resultId}"]`)) {
      item.classList.toggle("pending-remove", pending);
    }
    for (const trigger of document.querySelectorAll(`[data-remove-result="${resultId}"]`)) {
      trigger.disabled = pending;
    }
  }

  function flushPendingResultDeletes() {
    for (const resultId of pendingResultDeletes) {
      const url = `/results/${resultId}/delete`;
      if (navigator.sendBeacon) {
        navigator.sendBeacon(url, new Blob(["1"], { type: "text/plain" }));
      } else {
        fetch(url, {
          method: "POST",
          keepalive: true,
          headers: {
            Accept: "application/json",
            "X-Requested-With": "fetch",
          },
        }).catch(() => {});
      }
    }
  }

  async function removeReadyResult(resultId) {
    if (!resultId || pendingResultDeletes.has(resultId)) return;
    pendingResultDeletes.add(resultId);
    markResultPending(resultId, true);
    let response;
    try {
      response = await fetch(`/results/${resultId}/delete`, {
        method: "POST",
        keepalive: true,
        cache: "no-store",
        headers: {
          Accept: "application/json",
          "X-Requested-With": "fetch",
        },
      });
    } catch (_err) {
      pendingResultDeletes.delete(resultId);
      markResultPending(resultId, false);
      throw new Error("remove failed");
    }
    pendingResultDeletes.delete(resultId);
    if (!response.ok && response.status !== 404) {
      markResultPending(resultId, false);
      throw new Error("remove failed");
    }
    for (const item of document.querySelectorAll(`[data-result-id="${resultId}"]`)) {
      item.remove();
    }
    showToast("ready output removed");
  }

  function updateTaskRow(container, task) {
    const item = container.querySelector(`[data-task-id="${task.task_id}"]`);
    if (!item) return;
    const badge = item.querySelector(".status");
    const error = item.querySelector("[data-task-error]");
    const result = item.querySelector("[data-task-result]");
    const primary = item.querySelector("[data-task-primary]");
    const lead = item.querySelector("[data-task-lead]");
    const size = item.querySelector("[data-task-size]");
    const outputExt = item.querySelector("[data-task-output-ext]");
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
      lead.textContent = task.source_ext || "-";
    }
    if (size) {
      size.textContent = task.size || "-";
    }
    if (outputExt) {
      outputExt.textContent = task.output_ext || "-";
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

  window.addEventListener("pagehide", flushPendingResultDeletes);

  applySidebarState();

  document.addEventListener("click", (event) => {
    const trigger = event.target.closest("[data-panel-target]");
    if (!trigger) return;
    event.preventDefault();
    setActivePanel(trigger.dataset.panelTarget);
  });

  const hashMatch = window.location.hash.match(/^#op_(.+)$/);
  const hashTarget = hashMatch ? hashMatch[1] : "";
  if (hashTarget && document.getElementById(`op_${hashTarget}`)) {
    setActivePanel(hashTarget, false);
  } else {
    const activePanel = document.querySelector(".opview.act");
    if (activePanel) {
      setActivePanel(activePanel.id.replace(/^op_/, ""), false);
    }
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

  for (const trigger of document.querySelectorAll("[data-remove-result]")) {
    trigger.addEventListener("click", async (event) => {
      event.preventDefault();
      event.stopPropagation();
      const resultId = trigger.dataset.removeResult;
      try {
        await removeReadyResult(resultId);
      } catch (_err) {
        showToast("could not remove ready output");
      }
    });
  }

  for (const item of document.querySelectorAll("[data-result-id]")) {
    item.addEventListener("contextmenu", async (event) => {
      if (!window.confirm("Remove this ready output?")) {
        return;
      }
      event.preventDefault();
      try {
        await removeReadyResult(item.dataset.resultId);
      } catch (_err) {
        showToast("could not remove ready output");
      }
    });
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
