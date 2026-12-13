// The report is computed by benchmarks.drift_lab. Only answers live in this tab.
"use strict";

const copy = {
    en: {
        title: "Spot the drift", language: "Language", kicker: "Imaging lab · Synthetic data",
        steps: "Exercises", step: "Exercise", correct: "Correct", missed: "Take another look.",
        next: "Next exercise", restart: "Start again", progress: "Solved",
        metrics: "Measurements", samples: "Images and masks",
        maskHelp: "See the masks", masks: "White shows the selected pixels in the annotation and prediction. A black mask is empty. Image numbers start again for each device and period.",
        periods: ["Reference", "Current"],
        measures: ["Intensity", "Contrast", "Dice", "No overlap", "False alarms", "Images", "People"],
        missing: "No eligible cases", single: "Only one period",
        fields: ["Image", "Annotation", "Prediction"],
        halves: ["Empty", "Bright half", "Dark half", "Both halves"],
        pixel: "First bright column",
        help: "How do I read these numbers?",
        definitions: "S/* covers the whole site. The other columns show individual devices. Each person has equal weight within a group. Dice measures mask overlap from 0 to 1. Dice and the fraction with no overlap use positive cases. The false alarm rate uses negative cases. A dash means no eligible cases. Devices seen in only one period have no comparison.",
        reproduce: "Run this example in Python", guide: "Read the guide on GitHub",
        instructions: "These examples use scripted predictions. To recreate this report, run the command in the imaging/ directory with uv installed.",
    },
    fr: {
        title: "Repérez les dérives", language: "Langue", kicker: "Atelier d’imagerie · Données synthétiques",
        steps: "Exercices", step: "Exercice", correct: "Bonne réponse", missed: "Regardez de plus près.",
        next: "Exercice suivant", restart: "Recommencer", progress: "Exercices réussis",
        metrics: "Indicateurs", samples: "Images et masques",
        maskHelp: "Lire les masques", masks: "Dans l’annotation et la prédiction, les pixels sélectionnés apparaissent en blanc. Un masque tout noir est vide. La numérotation des images repart à 1 pour chaque appareil et chaque période.",
        periods: ["Référence", "Période actuelle"],
        measures: ["Intensité", "Contraste", "Dice", "Sans recouvrement", "Fausses alertes", "Images", "Personnes"],
        missing: "Aucun cas admissible", single: "Une seule période",
        fields: ["Image", "Annotation", "Prédiction"],
        halves: ["Vide", "Moitié claire", "Moitié sombre", "Les deux moitiés"],
        pixel: "Première colonne claire",
        help: "Comment lire ces chiffres ?",
        definitions: "S/* regroupe tout le site. Les autres colonnes correspondent aux appareils. Chaque personne a le même poids au sein d’un groupe. Le Dice mesure le recouvrement des masques de 0 à 1. Le Dice et la proportion sans recouvrement portent sur les cas positifs. Le taux de fausses alertes porte sur les cas négatifs. Un tiret indique qu’aucun cas ne convient au calcul. Il faut deux périodes pour comparer un appareil.",
        reproduce: "Reproduire cet exemple avec Python", guide: "Lire le guide sur GitHub",
        instructions: "Les prédictions sont simulées. Pour retrouver ces valeurs, installez uv et lancez cette commande depuis le dossier imaging/.",
    },
    nl: {
        title: "Herken de verschuiving", language: "Taal", kicker: "Beeldanalyse · Synthetische gegevens",
        steps: "Oefeningen", step: "Oefening", correct: "Juist", missed: "Kijk nog eens goed.",
        next: "Volgende oefening", restart: "Opnieuw beginnen", progress: "Opgelost",
        metrics: "Meetwaarden", samples: "Beelden en maskers",
        maskHelp: "Maskers lezen", masks: "De witte pixels geven de geselecteerde gebieden in de annotatie en de voorspelling aan. Een zwart masker is leeg. De beeldnummering begint voor elk apparaat en elke periode opnieuw bij 1.",
        periods: ["Referentieperiode", "Huidige periode"],
        measures: ["Intensiteit", "Contrast", "Dice", "Geen overlap", "Vals alarm", "Beelden", "Personen"],
        missing: "Geen geschikte gevallen", single: "Slechts één periode",
        fields: ["Beeld", "Annotatie", "Voorspelling"],
        halves: ["Leeg", "Lichte helft", "Donkere helft", "Beide helften"],
        pixel: "Eerste lichte kolom",
        help: "Hoe lees ik deze cijfers?",
        definitions: "S/* omvat de hele locatie. De andere kolommen tonen de afzonderlijke apparaten. Binnen een groep telt elke persoon even zwaar mee. De Dice-score meet de overlap van de maskers op een schaal van 0 tot 1. De Dice-score en het aandeel zonder overlap gaan over positieve gevallen. Het aandeel met vals alarm gaat over negatieve gevallen. Een streepje betekent dat er geen geschikte gevallen zijn. Voor een vergelijking per apparaat zijn twee periodes nodig.",
        reproduce: "Probeer dit voorbeeld in Python", guide: "Lees de handleiding op GitHub",
        instructions: "De voorspellingen zijn gesimuleerd. Installeer uv en voer deze opdracht uit in de map imaging/ om de cijfers zelf te berekenen.",
    },
    de: {
        title: "Veränderungen erkennen", language: "Sprache", kicker: "Bildanalyse · Synthetische Daten",
        steps: "Aufgaben", step: "Aufgabe", correct: "Richtig", missed: "Schauen Sie noch einmal hin.",
        next: "Nächste Aufgabe", restart: "Neu beginnen", progress: "Gelöst",
        metrics: "Messwerte", samples: "Bilder und Masken",
        maskHelp: "Masken lesen", masks: "Weiße Pixel markieren die ausgewählten Bereiche in Annotation und Vorhersage. Eine schwarze Maske ist leer. Die Bildnummern beginnen für jedes Gerät und jeden Zeitraum wieder bei 1.",
        periods: ["Referenzzeitraum", "Aktueller Zeitraum"],
        measures: ["Intensität", "Kontrast", "Dice", "Keine Überlappung", "Fehlalarme", "Bilder", "Personen"],
        missing: "Keine geeigneten Fälle", single: "Nur ein Zeitraum",
        fields: ["Bild", "Annotation", "Vorhersage"],
        halves: ["Leer", "Helle Hälfte", "Dunkle Hälfte", "Beide Hälften"],
        pixel: "Erste helle Spalte",
        help: "Wie lese ich die Zahlen?",
        definitions: "S/* umfasst den gesamten Standort. Die übrigen Spalten zeigen die einzelnen Geräte. Innerhalb einer Gruppe zählt jede Person gleich viel. Der Dice-Wert misst die Überlappung der Masken auf einer Skala von 0 bis 1. Der Dice-Wert und der Anteil ohne Überlappung beziehen sich auf positive Fälle, die Fehlalarmrate auf negative Fälle. Ein Strich bedeutet, dass geeignete Fälle fehlen. Ein Gerätevergleich setzt zwei Zeiträume voraus.",
        reproduce: "Dieses Beispiel in Python ausführen", guide: "Anleitung auf GitHub lesen",
        instructions: "Die Vorhersagen sind simuliert. Installieren Sie uv und führen Sie diesen Befehl im Verzeichnis imaging/ aus, um die Werte selbst zu berechnen.",
    },
};

const byId = id => document.getElementById(id);
const scenarios = Object.keys(window.DRIFT_DATA);
const answers = new Map();
let scenario, lang, labels, exercise;
let showImages = false;

function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
}

function tableWithHeader(columns) {
    const table = element("table");
    const header = table.createTHead().insertRow();
    for (const title of columns) {
        const cell = element("th", title);
        cell.scope = "col";
        header.append(cell);
    }
    return table;
}

function rowWithTitle(table, title) {
    const row = table.insertRow();
    const cell = element("th", title);
    cell.scope = "row";
    row.append(cell);
    return row;
}

function measurements(groups) {
    const format = new Intl.NumberFormat(lang, {maximumFractionDigits: 3});
    const table = tableWithHeader([labels.metrics, ...groups.map(g => "S/" + (g.device || "*"))]);
    table.createCaption().textContent = labels.periods.join("  →  ");
    const body = table.createTBody();
    const keys = ["intensity", "contrast", "dice", "noOverlap", "falseAlarm", "cases", "patients"];
    keys.forEach((key, index) => {
        const row = rowWithTitle(body, labels.measures[index]);
        for (const group of groups) {
            if (!group[key]) {
                if (index === 0) {
                    const cell = row.insertCell();
                    cell.rowSpan = 5;
                    cell.className = "unpaired";
                    cell.textContent = labels.single;
                }
                continue;
            }
            const [before, after] = group[key];
            const cell = row.insertCell();
            const pair = element("span", undefined, "pair");
            for (const value of [before, after]) {
                if (pair.firstChild) pair.append(element("span", " → ", "arrow"));
                if (value === null) {
                    pair.append(element("span", "—"), element("span", labels.missing, "sr"));
                } else {
                    pair.append(element("span", format.format(value)));
                }
            }
            if (before !== after) pair.classList.add("changed");
            cell.append(pair);
        }
    });
    return table;
}

// The demo PNGs repeat a 32-pixel scan line. The two mask bits select
// the bright half (1), the dark half (2), both (3) or neither (0).
function strip([low, high, start, truth, prediction], index) {
    const canvas = element("canvas");
    canvas.width = 32;
    canvas.height = 16;
    const mask = [null, truth, prediction][index];
    const description = index ? labels.halves[mask] :
        low + "–" + high + " · " + labels.pixel + " " + (start + 1);
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", description);
    canvas.title = description;
    const context = canvas.getContext("2d");
    for (let x = 0; x < canvas.width; x++) {
        const bright = (x - start + 32) % 32 < 16;
        const gray = bright ? high : low;
        context.fillStyle = index ? (mask & (bright ? 1 : 2) ? "#fff" : "#121212") :
            "rgb(" + [gray, gray, gray].join(",") + ")";
        context.fillRect(x, 0, 1, 16);
    }
    return canvas;
}

function images(groups) {
    const table = tableWithHeader([labels.samples, ...labels.fields]);
    table.className = "pictures";
    for (const group of groups.filter(g => g.samples)) {
        const body = table.createTBody();
        group.samples.forEach((period, time) => {
            period.forEach((sample, index) => {
                const row = rowWithTitle(body, "S/" + group.device + " · " + labels.periods[time] + " " + (index + 1));
                labels.fields.forEach((_, field) => row.insertCell().append(strip(sample, field)));
            });
        });
    }
    return table;
}

function view(samples) {
    const groups = window.DRIFT_DATA[scenario];
    byId("samples").hidden = !groups.some(g => g.samples);
    showImages = samples && !byId("samples").hidden;
    byId("metrics").setAttribute("aria-pressed", String(!showImages));
    byId("samples").setAttribute("aria-pressed", String(showImages));
    byId("help").textContent = showImages ? labels.maskHelp : labels.help;
    byId("definitions").textContent = showImages ? labels.masks : labels.definitions;
    byId("report").replaceChildren(showImages ? images(groups) : measurements(groups));
}

function solved(name) {
    return answers.get(name) === window.DRIFT_QUESTIONS[lang][name].correct;
}

function update() {
    const index = scenarios.indexOf(scenario);
    const done = solved(scenario);
    const count = scenarios.filter(solved).length;
    byId("score").textContent = labels.progress + "  " + count + " / " + scenarios.length;
    byId("cases").replaceChildren(...scenarios.map((name, i) => {
        const link = element("a", i + 1);
        link.href = "#" + lang + "/" + name;
        link.setAttribute("aria-label", labels.step + " " + (i + 1) + (solved(name) ? " · " + labels.correct : ""));
        if (solved(name)) link.className = "solved";
        if (scenario === name) link.setAttribute("aria-current", "step");
        return link;
    }));

    const selected = answers.get(scenario);
    Array.from(byId("answers").children).forEach((button, i) => {
        button.setAttribute("aria-pressed", String(selected === i));
        button.setAttribute("aria-disabled", String(done));
    });
    const feedback = byId("feedback");
    feedback.replaceChildren();
    if (selected !== undefined) {
        feedback.className = done ? "success" : "retry";
        feedback.append(element("strong", done ? labels.correct : labels.missed),
            element("p", exercise.explanation));
    }
    const next = [...scenarios.slice(index + 1), ...scenarios.slice(0, index)].find(name => !solved(name));
    byId("next").hidden = !next;
    if (next) byId("next").href = "#" + lang + "/" + next;
    byId("restart").hidden = count !== scenarios.length;
}

function render() {
    const [locale, name] = location.hash.slice(1).split("/");
    const preferred = locale || navigator.language.split("-")[0];
    lang = Object.hasOwn(copy, preferred) ? preferred : "en";
    labels = copy[lang];
    const previous = scenario;
    scenario = scenarios.includes(name) ? name : scenarios[0];
    exercise = window.DRIFT_QUESTIONS[lang][scenario];
    const folder = lang === "en" ? "" : lang + "/";
    document.documentElement.lang = lang;
    document.title = labels.title + " · AIMER2027";
    byId("home").href = folder + "index.html";
    byId("guide").href = "https://github.com/Smartappli/AIMER_2027/blob/main/docs/" + folder + "drift-lab.md";
    byId("languages").setAttribute("aria-label", labels.language);
    for (const link of byId("languages").children) {
        link.href = "#" + link.lang + "/" + scenario;
        link.setAttribute("aria-current", link.lang === lang ? "page" : "false");
    }
    byId("cases").setAttribute("aria-label", labels.steps);
    for (const id of ["kicker", "title", "metrics", "samples", "next",
        "restart", "reproduce", "instructions", "guide"]) {
        byId(id).textContent = labels[id];
    }
    byId("step").textContent = labels.step + " " + (scenarios.indexOf(scenario) + 1);
    byId("question").textContent = exercise.question;
    byId("command").textContent = "uv run --locked --only-group demo python -m benchmarks.drift_demo " + scenario;
    byId("answers").replaceChildren(...exercise.answers.map((answer, i) => {
        const button = element("button", answer);
        button.type = "button";
        button.addEventListener("click", () => {
            if (solved(scenario)) return;
            answers.set(scenario, i);
            update();
        });
        return button;
    }));
    view(previous === scenario && showImages);
    update();
    document.querySelector("main").hidden = false;
    if (previous && previous !== scenario) byId("question").focus();
}

byId("metrics").addEventListener("click", () => view(false));
byId("samples").addEventListener("click", () => view(true));
byId("restart").addEventListener("click", () => {
    answers.clear();
    if (scenario !== scenarios[0]) {
        location.hash = lang + "/" + scenarios[0];
    } else {
        view(false);
        update();
        byId("question").focus();
    }
});
window.addEventListener("hashchange", render);
render();
