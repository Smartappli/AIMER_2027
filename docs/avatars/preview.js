import { loadFace } from "./assets/face.js";
const text = {
  en: [
    "Scientific presenters",
    "Presenter",
    "Rotate",
    "Mouth position",
    "Workshop guide",
    "Rest",
    "Open",
    "Rounded",
    "Stretched",
  ],
  fr: [
    "Présentateurs scientifiques",
    "Présentation virtuelle",
    "Faire pivoter",
    "Position des lèvres",
    "Guide de l’atelier",
    "Repos",
    "Ouvertes",
    "Arrondies",
    "Étirées",
  ],
  nl: [
    "Wetenschappelijke presentatoren",
    "Presentator",
    "Draaien",
    "Mondstand",
    "Ateliergids",
    "Rust",
    "Open",
    "Gerond",
    "Spreidstand",
  ],
  de: [
    "Wissenschaftliche Präsentation",
    "Figur",
    "Drehen",
    "Mundstellung",
    "Werkstattleitfaden",
    "Ruhe",
    "Offen",
    "Gerundet",
    "Gespreizt",
  ],
};
const requested = new URLSearchParams(location.search).get("lang");
const lang = Object.hasOwn(text, requested) ? requested : "en",
  words = text[lang];
const el = (id) => document.getElementById(id);
document.documentElement.lang = lang;
document.title = words[0] + " · AIMER 2027";
["title", "choose", "angle", "mouth", "guide"].forEach((id, i) => (el(id).textContent = words[i]));
el("guide").href =
  "https://github.com/Smartappli/AIMER_2027/blob/main/docs/" +
  (lang === "en" ? "" : lang + "/") +
  "scientific-avatars.md";
for (const name of ["Nora", "Malik", "Lin", "Asha", "Amara", "Youssef", "Salma"])
  el("person").add(new Option(name, name.toLowerCase()));
words.slice(5).forEach((s, i) => el("pose").add(new Option(s, String(i))));
const canvas = document.querySelector("canvas"),
  slider = el("rotation").querySelector("input");
let controller, draw;
function render() {
  const shape = Number(el("pose").value);
  draw?.(shape, shape, 1, (Number(slider.value) * Math.PI) / 180);
}
async function show() {
  controller?.abort();
  draw = null;
  const request = (controller = new AbortController()),
    name = el("person").value;
  document.querySelector(".portrait").style.backgroundImage = "url(assets/" + name + ".webp)";
  canvas.hidden = el("rotation").hidden = el("expression").hidden = true;
  try {
    const scene = await loadFace(canvas, "assets/", name, request.signal);
    if (request.signal.aborted) return;
    draw = scene;
    canvas.hidden = el("rotation").hidden = el("expression").hidden = false;
    render();
  } catch {
    /* The portrait is already visible when WebGL is unavailable. */
  }
}
slider.oninput = el("pose").onchange = render;
el("person").onchange = show;
show();
