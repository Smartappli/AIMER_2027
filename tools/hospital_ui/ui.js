"use strict";

const byId = (id) => document.getElementById(id);
const form = byId("settings");
const field = (name) => form.elements.namedItem(name);
const languages = ["fr", "en", "nl", "de"];
const preferred = (navigator.language || "en").slice(0, 2);
let language = localStorage.getItem("aimer-install-language") || preferred;
if (!languages.includes(language)) language = "en";
let session = location.hash.slice(1) || sessionStorage.getItem("aimer-session") || "";
if (location.hash) {
  sessionStorage.setItem("aimer-session", session);
  history.replaceState(null, "", "/");
}
let messages = {};
let mode = "standalone";
let screen = "choose";
let current = { status: "idle" };
let picker;
let pollTimer;
let readiness = null;
let inspection = 0;
const t = (key) => messages[key]?.[languages.indexOf(language)] ?? key;

function error(message = "") {
  byId("error").textContent = message;
  byId("error").hidden = !message;
}

async function api(path, body) {
  const options = { headers: { Authorization: "Bearer " + session } };
  if (body !== undefined) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch("/api/" + path, options);
  } catch {
    throw new Error(t("connection"));
  }
  if (response.status === 403) throw new Error(t("session"));
  const data = await response.json();
  if (!response.ok) {
    const problem = new Error(
      data.code && messages[data.code] ? t(data.code) : data.error || t("connection"),
    );
    problem.field = data.field;
    problem.failed = data.failed;
    throw problem;
  }
  return data;
}

function show(page, focus = true) {
  screen = page;
  const pages = ["choose", "settings", "progress"];
  pages.forEach((id, i) => {
    byId(id).hidden = page !== id;
    const step = byId("steps").children[i];
    if (page === id) step.setAttribute("aria-current", "step");
    else step.removeAttribute("aria-current");
  });
  if (focus) byId(page).querySelector("h2").focus();
}

function settings() {
  byId("form-title").textContent = t(mode);
  byId("dir-label").textContent = t(mode === "resume" ? "existing" : "directory");
  byId("dir-help").textContent = t(mode === "resume" ? "resumeHelp" : "dirHelp");
  form.querySelectorAll("[data-for]").forEach((group) => {
    group.hidden = !group.dataset.for.split(" ").includes(mode);
  });
  form.querySelectorAll("input").forEach((input) => {
    input.disabled = Boolean(input.closest("[data-for][hidden]"));
  });
  byId("prepare").hidden = mode === "resume";
  byId("install").textContent = t(mode === "resume" ? "resume" : "install");
  preview();
}

function preview() {
  let host = "";
  if (mode === "standalone" && field("site").value && field("domain").value) {
    host = field("site").value + "." + field("domain").value;
  } else if (mode === "node") {
    try {
      host = new URL(field("portal").value).origin;
    } catch {
      host = "";
    }
  }
  byId("impact").textContent = t(
    { standalone: "impactStandalone", node: "impactNode", resume: "impactResume" }[mode],
  );
  byId("action-effect").textContent = t(mode === "resume" ? "resumeEffect" : "prepareEffect");
  const directory = field("directory").value;
  const details = [[t("directory"), directory]];
  if (host) details.push([t("target"), host]);
  if (mode !== "resume") {
    const data =
      field("data_dir").value ||
      (directory &&
        directory.replace(/[\\/]$/, "") + (directory.includes("\\") ? "\\" : "/") + "data");
    details.push([t("data"), data]);
  }
  if (mode === "standalone") {
    details.push(
      [t("admin"), field("admin_email").value],
      [t("owner"), field("owner_email").value],
      [t("port"), field("port").value],
      [t("gatewayPort"), field("gateway_port").value],
    );
  }
  const list = document.createElement("dl");
  for (const [label, value] of details) {
    if (!value) continue;
    const term = document.createElement("dt"),
      description = document.createElement("dd");
    term.textContent = label;
    description.textContent = value;
    list.append(term, description);
  }
  byId("preview").replaceChildren(list);
  field("owner_email").setCustomValidity(
    mode === "standalone" &&
      field("owner_email").value &&
      field("owner_email").value.toLowerCase() === field("admin_email").value.toLowerCase()
      ? t("distinct")
      : "",
  );
  field("gateway_port").setCustomValidity(
    mode === "standalone" && field("port").value === field("gateway_port").value
      ? t("differentPorts")
      : "",
  );
}

function result() {
  const status = current.status;
  byId("result-title").textContent = t(status);
  byId("result-site").textContent = current.site + " · " + current.directory;
  const phases = current.phases.map((step) => {
    const item = document.createElement("li");
    item.textContent = t(step);
    return item;
  });
  byId("phases").replaceChildren(...phases);
  byId("meter").hidden = status !== "running";
  const hint = "fix_" + current.phases.at(-1);
  byId("outcome").textContent =
    status === "failed"
      ? [messages[hint] ? t(hint) : t("failureHelp"), current.error].join(" ")
      : status === "prepared"
        ? t("preparedHelp")
        : status === "ready" && current.mode === "standalone"
          ? t(current.medical ? "keysReady" : "medical")
          : "";
  byId("credentials").hidden = current.mode !== "standalone" || status === "running";
  byId("credentials").textContent = t("passwords");
  byId("again").hidden = status === "running";
  byId("apply").hidden = !["prepared", "failed"].includes(status) || current.medical;
  byId("medical-check").hidden = !(
    current.mode === "standalone" &&
    (status === "ready" || (current.medical && status === "failed"))
  );
  byId("open").hidden = status !== "ready";
  if (status === "ready" && /^https?:\/\//.test(current.url)) byId("open").href = current.url;
}

function translate() {
  document.documentElement.lang = language;
  document.title = "AIMER 2027 · " + t("title");
  byId("language").value = language;
  document.querySelectorAll("[data-i]").forEach((el) => {
    el.textContent = t(el.dataset.i);
  });
  settings();
  renderReadiness();
  if (screen === "progress") result();
}

function update(data) {
  current = data;
  result();
  show("progress", screen !== "progress");
  clearTimeout(pollTimer);
  if (data.status === "running") pollTimer = setTimeout(poll, 1200);
}

async function poll() {
  try {
    update(await api("status"));
    error();
  } catch (e) {
    error(e.message);
    pollTimer = setTimeout(poll, 3000);
  }
}

function renderReadiness() {
  const report = byId("readiness");
  byId("edit-port").hidden = !readiness?.some((key) => ["portal", "gateway", "ports"].includes(key));
  report.classList.toggle("error", Boolean(readiness?.length) && readiness[0] !== "running");
  report.textContent =
    readiness === null
      ? ""
      : readiness.length
        ? readiness.map((key) => t("check_" + key)).join(" ")
        : t("check_ok");
}

byId("edit-port").onclick = () => {
  const input = field(readiness.includes("portal") ? "port" : "gateway_port");
  input.closest("details").open = true;
  input.focus();
};

function clearReadiness() {
  inspection++;
  readiness = null;
  renderReadiness();
}

function busy(value) {
  for (const id of ["install", "prepare", "apply", "medical-check", "preflight", "back"])
    byId(id).disabled = value;
}

byId("preflight").onclick = async () => {
  if (!field("directory").reportValidity()) return;
  clearReadiness();
  const request = inspection;
  const data = { mode, directory: field("directory").value };
  if (mode === "standalone") {
    for (const name of ["port", "gateway_port"]) {
      if (!field(name).checkValidity()) {
        field(name).closest("details").open = true;
        field(name).reportValidity();
        return;
      }
      data[name] = field(name).value;
    }
  }
  error();
  busy(true);
  readiness = ["running"];
  renderReadiness();
  try {
    const report = await api("preflight", data);
    if (request === inspection) readiness = report.failed;
  } catch (e) {
    if (request === inspection) {
      readiness = null;
      error(e.message);
    }
  } finally {
    busy(false);
    renderReadiness();
  }
};

async function submit(data) {
  error();
  clearReadiness();
  const request = inspection;
  busy(true);
  if (!data.prepare && data.mode !== "resume") {
    readiness = ["running"];
    renderReadiness();
  }
  try {
    const next = await api("install", data);
    field("token").value = "";
    update(next);
  } catch (e) {
    readiness = null;
    renderReadiness();
    if (e.failed) {
      if (request === inspection) {
        readiness = e.failed;
        renderReadiness();
      }
      return;
    }
    error(e.message);
    if (e.field && field(e.field)) {
      const input = field(e.field);
      if (input.closest("details")) input.closest("details").open = true;
      input.focus();
    }
  } finally {
    busy(false);
  }
}

function enter(nextMode) {
  mode = nextMode;
  clearReadiness();
  error();
  settings();
  show("settings");
}

function pickerButton(label, fn) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.addEventListener("click", fn);
  return button;
}

function selectPath(path) {
  field(picker).value = path;
  clearReadiness();
  preview();
  byId("folders").close();
  field(picker).focus();
}

async function list(path) {
  try {
    const data = await api("browse", { path, certificates: picker === "ca_file" });
    const focusedEntry = document.activeElement?.closest("#entries, #roots");
    byId("location").value = data.path;
    byId("parent").onclick = () => list(data.parent);
    byId("roots").replaceChildren(
      ...data.roots.map((root) => pickerButton(root, () => list(root))),
    );
    byId("entries").replaceChildren(
      ...data.entries.map((entry) => {
        const item = document.createElement("li");
        item.append(
          pickerButton(entry.name + (entry.dir ? "/" : ""), () =>
            entry.dir ? list(entry.path) : selectPath(entry.path),
          ),
        );
        return item;
      }),
    );
    byId("select").hidden = picker === "ca_file";
    byId("select").onclick = () => {
      let chosen = data.path;
      if (picker === "directory" && mode !== "resume") {
        const separator = chosen.includes("\\") ? "\\" : "/";
        chosen =
          chosen.replace(/[\\/]$/, "") + separator + "aimer-" + (field("site").value || "hospital");
      }
      selectPath(chosen);
    };
    if (!byId("folders").open) byId("folders").showModal();
    else if (focusedEntry) byId("location").focus();
  } catch (e) {
    if (byId("folders").open) byId("folders").close();
    error(e.message);
  }
}

byId("next").onclick = () => enter(document.querySelector('input[name="mode"]:checked').value);
byId("resume").onclick = () => enter("resume");
byId("back").onclick = byId("again").onclick = () => {
  error();
  show("choose");
};
byId("apply").onclick = () => submit({ mode: "resume", directory: current.directory });
byId("medical-check").onclick = () =>
  submit({ mode: "resume", directory: current.directory, medical: true });
byId("language").onchange = (event) => {
  language = event.target.value;
  localStorage.setItem("aimer-install-language", language);
  translate();
};
form.addEventListener("input", preview);
form.addEventListener("input", clearReadiness);
form.addEventListener("submit", (event) => {
  event.preventDefault();
  submit({
    ...Object.fromEntries(new FormData(form)),
    mode,
    prepare: event.submitter === byId("prepare"),
  });
});
document.querySelectorAll(".picker").forEach((button) => {
  button.onclick = () => {
    picker = button.dataset.field;
    list(field(picker).value);
  };
});
byId("cancel").onclick = () => byId("folders").close();
byId("go").onclick = () => list(byId("location").value);
byId("location").onkeydown = (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    list(event.target.value);
  }
};

async function init() {
  try {
    messages = await (await fetch("/messages.json")).json();
    translate();
    show("choose", false);
    const [defaults, stored] = await Promise.all([api("defaults"), api("status")]);
    field("directory").value = defaults.directory;
    preview();
    if (stored.status !== "idle") update(stored);
  } catch (e) {
    error(e.message);
  }
}
init();
