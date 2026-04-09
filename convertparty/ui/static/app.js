(function () {
  const toast = document.getElementById("toast");
  const toastBody = document.getElementById("toastb");
  const toastClose = document.getElementById("toastc");
  const supportNode = document.getElementById("support-matrix");
  const optionNode = document.getElementById("conversion-option-matrix");
  const body = document.body;
  const supportMatrix = supportNode ? JSON.parse(supportNode.textContent || "{}") : {};
  const conversionOptionMatrix = optionNode ? JSON.parse(optionNode.textContent || "{}") : {};
  const compoundExtensions = {
    "tar.gz": "tar.gz",
    "tar.xz": "tar.xz",
    "tar.bz2": "tar.bz2",
    "tar.zst": "tar.zst",
    tgz: "tar.gz",
    txz: "tar.xz",
    tbz2: "tar.bz2",
    tbz: "tar.bz2",
    tzst: "tar.zst",
  };
  const routeSearchInputs = [...document.querySelectorAll("[data-route-search]")];
  const trays = [...document.querySelectorAll(".optray")];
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

  function setActiveTray(target, updateHash = true) {
    for (const tray of trays) {
      tray.classList.toggle("act", !!target && tray.dataset.tray === target);
    }
    for (const trigger of document.querySelectorAll("[data-tray-target]")) {
      trigger.classList.toggle("act", trigger.dataset.trayTarget === target);
    }
    for (const homeTrigger of document.querySelectorAll("[data-home-target]")) {
      homeTrigger.classList.toggle("act", !target);
    }
    if (!updateHash) return;
    const base = `${window.location.pathname}${window.location.search}`;
    const next = target ? `${base}#tray_${target}` : base;
    window.history.replaceState(null, "", next);
  }

  function toggleTray(target) {
    const active = document.querySelector(".optray.act");
    const current = active ? active.dataset.tray : "";
    setActiveTray(current === target ? "" : target);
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
    const lowered = name.toLowerCase();
    const knownSuffixes = Object.keys(compoundExtensions).sort((left, right) => right.length - left.length);
    for (const suffix of knownSuffixes) {
      if (lowered.endsWith(`.${suffix}`) || lowered === suffix) {
        return compoundExtensions[suffix];
      }
    }
    const dot = lowered.lastIndexOf(".");
    return dot === -1 ? "" : lowered.slice(dot + 1);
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
    const selectedValue = select.value;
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
      if (output === selectedValue) {
        option.selected = true;
      }
      select.appendChild(option);
    }
    select.disabled = false;
  }

  function sharedInputExtension(files) {
    if (!files.length) return "";
    const exts = new Set(files.map((file) => extensionFor(file.name)));
    return exts.size === 1 ? [...exts][0] : "";
  }

  function schemaForSelection(files, outputFormat) {
    const inputExt = sharedInputExtension(files);
    if (!inputExt || !outputFormat) return null;
    return conversionOptionMatrix[inputExt]?.[outputFormat] || null;
  }

  function fieldMarkup(field) {
    if (field.type === "select") {
      const options = (field.choices || [])
        .map((choice) => `<option value="${choice.value}">${choice.label}</option>`)
        .join("");
      return `
        <label class="field conversion-field">
          <span>${field.label}</span>
          <select name="${field.name}">
            ${options}
          </select>
        </label>
      `;
    }
    return "";
  }

  function renderConversionOptions(form, files, outputFormat) {
    const shell = form.querySelector("[data-conversion-shell]");
    const toggle = form.querySelector("[data-conversion-toggle]");
    const tray = form.querySelector("[data-conversion-tray]");
    const grid = form.querySelector("[data-conversion-options]");
    if (!shell || !toggle || !tray || !grid) return false;
    const schema = schemaForSelection(files, outputFormat);
    if (!schema || !schema.fields || !schema.fields.length) {
      shell.classList.add("is-hidden");
      toggle.setAttribute("aria-expanded", "false");
      tray.hidden = true;
      grid.innerHTML = "";
      return false;
    }
    shell.classList.remove("is-hidden");
    toggle.querySelector("span").textContent = schema.summary || "conversion options";
    const description = schema.description ? `<p class="conversion-options-copy">${schema.description}</p>` : "";
    grid.innerHTML = `${description}${schema.fields.map((field) => fieldMarkup(field)).join("")}`;
    return true;
  }

  function applyRouteSearch(query) {
    const needle = query.trim().toLowerCase();
    for (const section of document.querySelectorAll("[data-route-section]")) {
      let visibleCount = 0;
      for (const row of section.querySelectorAll("[data-route-row]")) {
        const haystack = row.dataset.routeSearchText || "";
        const matches = !needle || haystack.includes(needle);
        row.hidden = !matches;
        if (matches) {
          visibleCount += 1;
        }
      }
      section.hidden = visibleCount === 0;
      if ("open" in section) {
        section.open = !!needle && visibleCount > 0;
      }
    }
    const hasVisibleRows = !!document.querySelector("[data-route-row]:not([hidden])");
    for (const emptyNote of document.querySelectorAll("[data-route-empty]")) {
      emptyNote.classList.toggle("is-hidden", hasVisibleRows);
    }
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
    const hasOptions = renderConversionOptions(form, files, outputSelect.value);
    submitButton.disabled = outputs.length === 0;
    if (!files.length) {
      hint.textContent = "supported outputs for the current selection will appear here automatically.";
    } else if (outputs.length) {
      hint.textContent = hasOptions
        ? `shared outputs: ${outputs.join(", ")}`
        : `shared outputs: ${outputs.join(", ")}. this route is using tool defaults.`;
    } else {
      hint.innerHTML = 'no output files available for this file type. <a href="#tray_routes" data-tray-target="routes">available conversions</a>';
    }
  }

  async function submitServerLog(form) {
    const formData = new FormData(form);
    const response = await fetch("/server-log", {
      method: "POST",
      body: formData,
      headers: { Accept: "application/json" },
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || !payload.ok) {
      throw new Error(payload.error || "log failed");
    }
    form.reset();
    showToast("message sent to server log");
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
      primary.href = task.result_id ? `/results/${task.result_id}` : (container.dataset.jobUrl || window.location.pathname);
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

  if (routeSearchInputs.length) {
    const syncRouteSearch = (value, source) => {
      for (const input of routeSearchInputs) {
        if (input !== source) {
          input.value = value;
        }
      }
      applyRouteSearch(value);
    };
    for (const input of routeSearchInputs) {
      input.addEventListener("input", () => syncRouteSearch(input.value, input));
    }
    applyRouteSearch(routeSearchInputs[0].value || "");
  }

  window.addEventListener("pagehide", flushPendingResultDeletes);

  applySidebarState();

  document.addEventListener("click", (event) => {
    const trayTrigger = event.target.closest("[data-tray-target]");
    if (trayTrigger) {
      event.preventDefault();
      toggleTray(trayTrigger.dataset.trayTarget);
      return;
    }
    const homeTrigger = event.target.closest("[data-home-target]");
    if (homeTrigger && window.location.pathname === "/") {
      event.preventDefault();
      setActiveTray("");
      return;
    }
    const activeTray = document.querySelector(".optray.act");
    if (!activeTray) return;
    if (event.target.closest("#ops") || event.target.closest("#opstack")) return;
    setActiveTray("");
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      setActiveTray("");
    }
  });

  const hashMatch = window.location.hash.match(/^#tray_(.+)$/);
  const hashTarget = hashMatch ? hashMatch[1] : "";
  if (hashTarget && document.querySelector(`.optray[data-tray="${hashTarget}"]`)) {
    setActiveTray(hashTarget, false);
  } else {
    setActiveTray("", false);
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
    const dashboardForm = document.querySelector("[data-dashboard-form]");
    const outputSelect = dashboardForm?.querySelector("[data-output-select]");
    const optionsToggle = dashboardForm?.querySelector("[data-conversion-toggle]");
    const optionsTray = dashboardForm?.querySelector("[data-conversion-tray]");
    if (outputSelect) {
      outputSelect.addEventListener("change", updateDashboardForm);
    }
    if (optionsToggle && optionsTray) {
      optionsToggle.addEventListener("click", () => {
        const next = optionsTray.hidden;
        optionsTray.hidden = !next;
        optionsToggle.setAttribute("aria-expanded", String(next));
      });
    }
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

  for (const form of document.querySelectorAll("[data-log-form]")) {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        await submitServerLog(form);
      } catch (_err) {
        showToast("could not send message to server log");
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
