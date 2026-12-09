import { loadFace } from "./avatars/face.js";

const panel = document.querySelector("#presenter");
const form = panel.querySelector("form"),
  choice = form.elements.avatar;
const stage = panel.querySelector(".presenter-stage"),
  canvas = panel.querySelector("canvas");
const portrait = panel.querySelector(".presenter-portrait");
const playback = panel.querySelector(".presenter-playback");
const read = panel.querySelector("[data-read]"),
  stop = panel.querySelector("[data-stop]");
const angle = panel.querySelector("input[type=range]");
const yaw = () => (Number(angle.value) * Math.PI) / 180;
const status = panel.querySelector("[role=status]");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const synth = window.speechSynthesis;
let person = panel.dataset.current,
  asset,
  draw,
  frame,
  utterance;

function silence(cancel = true) {
  const active = utterance;
  utterance = null;
  if (active && cancel) synth.cancel();
  cancelAnimationFrame(frame);
  if (draw) draw(0, 0, 0, yaw());
  read.disabled = false;
  stop.disabled = true;
}
async function show() {
  silence();
  asset?.abort();
  draw = null;
  canvas.hidden = true;
  angle.closest("label").hidden = true;
  portrait.dataset.person = person;
  stage.hidden = playback.hidden = person === "none";
  if (stage.hidden || reduced.matches) return;
  const controller = new AbortController();
  asset = controller;
  try {
    const render = await loadFace(canvas, panel.dataset.assets, person, controller.signal);
    if (!controller.signal.aborted && render) {
      draw = render;
      draw(0, 0, 0, yaw());
      canvas.hidden = false;
      angle.closest("label").hidden = false;
    }
  } catch {
    /* The portrait remains available when the device cannot render the mesh. */
  }
}
canvas.addEventListener("webglcontextlost", (event) => {
  event.preventDefault();
  canvas.hidden = true;
  draw = null;
});
canvas.addEventListener("webglcontextrestored", show);
reduced.addEventListener("change", show);
angle.addEventListener("input", () => {
  if (draw) draw(0, 0, 0, yaw());
});
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submit = form.querySelector("button");
  const data = new FormData(form);
  submit.disabled = choice.disabled = true;
  try {
    const reply = await fetch(form.action, {
      method: "POST",
      body: data,
      headers: { Accept: "application/json" },
    });
    if (!reply.ok) throw Error();
    person = (await reply.json()).avatar;
    panel.dataset.current = person;
    status.textContent = "";
    await show();
  } catch {
    choice.value = person;
    status.textContent = panel.dataset.failed;
  } finally {
    submit.disabled = choice.disabled = false;
  }
});

function viseme(letter) {
  if (/[ouwöü]/.test(letter)) return 2;
  if (/[eiyéèêëï]/.test(letter)) return 3;
  if (/[aàäâh]/.test(letter)) return 1;
  return 0;
}
function speak(parts, voice, lang) {
  if (!parts.length) {
    silence(false);
    return;
  }
  const text = parts.shift();
  const speech = new SpeechSynthesisUtterance(text);
  utterance = speech;
  speech.voice = voice;
  speech.lang = lang;
  read.disabled = true;
  stop.disabled = false;
  let start = 0,
    index = 0,
    end = text.length,
    tick = 0,
    previous = 0,
    next = 0;
  speech.onboundary = (event) => {
    if (event.name !== "word" || utterance !== speech) return;
    index = event.charIndex;
    end = index + (event.charLength || text.slice(index).match(/^\S+/u)?.[0].length || 1);
    start = performance.now();
  };
  function animate(now) {
    if (utterance !== speech || !draw || reduced.matches) return;
    const offset = index + Math.floor((now - start) / 72);
    const shape = offset < end ? viseme((text[offset] || "").toLowerCase()) : 0;
    if (shape !== next) {
      previous = next;
      next = shape;
      tick = now;
    }
    draw(previous, next, Math.min(1, (now - tick) / 65), yaw() + 0.018 * Math.sin(now / 580));
    frame = requestAnimationFrame(animate);
  }
  speech.onstart = () => {
    if (utterance === speech) {
      start = performance.now();
      frame = requestAnimationFrame(animate);
    }
  };
  speech.onend = () => {
    if (utterance === speech) {
      cancelAnimationFrame(frame);
      speak(parts, voice, lang);
    }
  };
  speech.onerror = () => {
    if (utterance === speech) {
      silence(false);
      status.textContent = panel.dataset.unavailable;
    }
  };
  synth.speak(speech);
}
function localVoice() {
  const lang = document.documentElement.lang.split("-")[0].toLowerCase();
  return synth
    ?.getVoices()
    .find((v) => v.localService && v.lang.toLowerCase().split(/[-_]/)[0] === lang);
}
read.addEventListener("click", () => {
  const voice = localVoice();
  if (!voice) {
    status.textContent = panel.dataset.unavailable;
    return;
  }
  const parts = Array.from(document.querySelectorAll("[data-presenter-speech]"), (el) =>
    el.textContent.trim(),
  ).filter(Boolean);
  status.textContent = "";
  speak(parts.length ? parts : [panel.dataset.intro], voice, document.documentElement.lang);
});
stop.addEventListener("click", () => silence());
window.addEventListener("pagehide", () => {
  silence();
  asset?.abort();
});
window.addEventListener("pageshow", (event) => {
  if (event.persisted) show();
});
synth?.getVoices();
show();
