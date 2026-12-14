// The page runs from a local checkout. Only a deliberate download saves the lab notebook.
"use strict";

const copy = {
    en: {
        language: "Language",
        title: "Hands-on imaging",
        kicker: "32 practical labs · Public data",
        steps: "Practical labs",
        step: "Lab",
        correct: "Validated",
        missed: "Try again",
        next: "Next lab",
        restart: "Start again",
        progress: "Completed",
        check: "Check",
        reset: "Reset this lab",
        download: "Save my notebook",
        saveHint: "Validated labs only. Reloading clears your work.",
        credits: "Data sources and licences",
        live: "Experiment",
        metrics: "Synthetic report",
        samples: "Synthetic images",
        scope: "Device or site",
        limit: "Allowed Dice drop",
        drop: "Observed drop",
        review: "Review",
        yes: "Yes",
        no: "No",
        dark: "Dark half",
        bright: "Bright half",
        threshold: "Confidence threshold",
        remove: "Exclude the verified false detection",
        count: "Detections",
        tp: "Matched",
        fp: "Extra",
        fn: "Missed",
        boxes: "Dashed boxes show annotations. Solid boxes show simulated detections.",
        field: "A microscopy field with twelve annotated nuclei",
        separate: "Separate device histories",
        unassigned: "No device selected",
        clean: "Negative images without an alert",
        falseCount: "Negative images with an alert",
        negatives: "Negative images",
        rate: "False alarm rate",
        none: "Not measurable",
        equal: "Equal weight per person",
        imageMean: "Equal weight per image",
        shift: "Shift to the right (px)",
        sky: "Broad region of sky",
        cracks: "Narrow cracks",
        overlay: "Red marks the reference, cyan the shifted mask. They overlap in white.",
        train: "Training",
        candidate: "Test candidate",
        files: "Matching files",
        pixels: "Identical pixels",
        orientations: "Match after orientation check",
        seen: "Mirrored copy found",
        synthetic: "The labs combine public samples and simulations. The readings, predictions and site decisions are teaching examples.",
        instructions: "This command recreates the teaching data from the imaging/ directory with uv.",
        mean: "Mean",
        reproduce: "Run this example in Python", guide: "Read the lab guide",
        maskHelp: "See the masks", masks: "White shows the selected pixels in the annotation and prediction. A black mask is empty. Image numbers start again for each device and period.",
        periods: ["Reference", "Current"],
        measures: ["Intensity", "Contrast", "Dice", "No overlap", "False alarms", "Images", "People"],
        missing: "No eligible cases", single: "Only one period",
        fields: ["Image", "Annotation", "Prediction"],
        halves: ["Empty", "Bright half", "Dark half", "Both halves"],
        pixel: "First bright column",
        help: "How do I read these numbers?",
        definitions: "S/* covers the whole site. The other columns show individual devices. Each person has equal weight within a group. Dice measures mask overlap from 0 to 1. Dice and the fraction with no overlap use positive cases. The false alarm rate uses negative cases. A dash means no eligible cases. Devices seen in only one period have no comparison.",
    },
    fr: {
        language: "Langue",
        title: "L’imagerie en pratique",
        kicker: "32 travaux pratiques · Données publiques",
        steps: "Travaux pratiques",
        step: "TP",
        correct: "TP validé",
        missed: "Encore un essai",
        next: "TP suivant",
        restart: "Tout recommencer",
        progress: "TP validés",
        check: "Vérifier",
        reset: "Réinitialiser ce TP",
        download: "Télécharger mon carnet",
        saveHint: "Seuls les TP validés figurent dans le carnet. Recharger la page efface votre travail.",
        credits: "Sources et licences des données",
        live: "Manipulation",
        metrics: "Rapport fictif",
        samples: "Images fictives",
        scope: "Appareil ou site",
        limit: "Baisse de Dice tolérée",
        drop: "Baisse observée",
        review: "À vérifier",
        yes: "Oui",
        no: "Non",
        dark: "Moitié sombre",
        bright: "Moitié claire",
        threshold: "Seuil de confiance",
        remove: "Écarter la fausse détection confirmée",
        count: "Détections",
        tp: "Correctes",
        fp: "En trop",
        fn: "Manquées",
        boxes: "Les pointillés délimitent les annotations. Les traits pleins montrent les détections simulées.",
        field: "Champ de microscopie avec douze noyaux annotés",
        separate: "Historiques distincts",
        unassigned: "Aucun appareil choisi",
        clean: "Images négatives sans alerte",
        falseCount: "Images négatives avec alerte",
        negatives: "Images négatives",
        rate: "Taux de fausses alertes",
        none: "Non mesurable",
        equal: "Poids égal par personne",
        imageMean: "Poids égal par image",
        shift: "Décalage vers la droite (px)",
        sky: "Zone de ciel étendue",
        cracks: "Fissures fines",
        overlay: "Le rouge indique la référence, le cyan le masque décalé. Leur intersection apparaît en blanc.",
        train: "Entraînement",
        candidate: "Candidat au test",
        files: "Fichiers identiques",
        pixels: "Pixels identiques",
        orientations: "Correspondance après réorientation",
        seen: "Copie miroir repérée",
        synthetic: "Les TP associent des données publiques à des simulations. Les lectures, prédictions et décisions des sites sont des exemples pédagogiques.",
        instructions: "Lancez cette commande avec uv depuis le dossier imaging/ pour retrouver les données du TP.",
        mean: "Moyenne",
        reproduce: "Reproduire cet exemple avec Python", guide: "Lire le guide du TP",
        maskHelp: "Lire les masques", masks: "Dans l’annotation et la prédiction, les pixels sélectionnés apparaissent en blanc. Un masque tout noir est vide. La numérotation des images repart à 1 pour chaque appareil et chaque période.",
        periods: ["Référence", "Période actuelle"],
        measures: ["Intensité", "Contraste", "Dice", "Sans recouvrement", "Fausses alertes", "Images", "Personnes"],
        missing: "Aucun cas admissible", single: "Une seule période",
        fields: ["Image", "Annotation", "Prédiction"],
        halves: ["Vide", "Moitié claire", "Moitié sombre", "Les deux moitiés"],
        pixel: "Première colonne claire",
        help: "Comment lire ces chiffres ?",
        definitions: "S/* regroupe tout le site. Les autres colonnes correspondent aux appareils. Chaque personne a le même poids au sein d’un groupe. Le Dice mesure le recouvrement des masques de 0 à 1. Le Dice et la proportion sans recouvrement portent sur les cas positifs. Le taux de fausses alertes porte sur les cas négatifs. Un tiret indique qu’aucun cas ne convient au calcul. Il faut deux périodes pour comparer un appareil.",
    },
    nl: {
        language: "Taal",
        title: "Zelf aan de slag met beelden",
        kicker: "32 practica · Openbare gegevens",
        steps: "Practica",
        step: "Practicum",
        correct: "Geslaagd",
        missed: "Probeer het opnieuw",
        next: "Volgend practicum",
        restart: "Opnieuw beginnen",
        progress: "Voltooid",
        check: "Controleren",
        reset: "Practicum herstellen",
        download: "Mijn werkboek downloaden",
        saveHint: "Alleen voltooide practica komen in het werkboek. Bij het herladen verdwijnt uw werk.",
        credits: "Bronnen en licenties",
        live: "Proef",
        metrics: "Fictief rapport",
        samples: "Fictieve beelden",
        scope: "Apparaat of locatie",
        limit: "Toegestane daling van de Dice-score",
        drop: "Gemeten daling",
        review: "Controle nodig",
        yes: "Ja",
        no: "Nee",
        dark: "Donkere helft",
        bright: "Lichte helft",
        threshold: "Betrouwbaarheidsdrempel",
        remove: "Bevestigde foutieve detectie uitsluiten",
        count: "Detecties",
        tp: "Correct",
        fp: "Te veel",
        fn: "Gemist",
        boxes: "Stippellijnen tonen de annotaties. Doorgetrokken lijnen tonen de gesimuleerde detecties.",
        field: "Microscoopbeeld met twaalf gemarkeerde celkernen",
        separate: "Afzonderlijke meetreeksen",
        unassigned: "Geen apparaat gekozen",
        clean: "Negatieve beelden zonder alarm",
        falseCount: "Negatieve beelden met alarm",
        negatives: "Negatieve beelden",
        rate: "Aandeel valse alarmen",
        none: "Niet meetbaar",
        equal: "Gelijk gewicht per persoon",
        imageMean: "Gelijk gewicht per beeld",
        shift: "Verschuiving naar rechts (px)",
        sky: "Groot stuk lucht",
        cracks: "Smalle scheuren",
        overlay: "Rood geeft de referentie aan en cyaan het verschoven masker. De overlap is wit.",
        train: "Training",
        candidate: "Kandidaat voor de testset",
        files: "Identieke bestanden",
        pixels: "Identieke pixels",
        orientations: "Gelijk na heroriëntatie",
        seen: "Gespiegelde kopie gevonden",
        synthetic: "De practica combineren openbare gegevens en simulaties. De beoordelingen, voorspellingen en beslissingen van de locaties zijn oefenvoorbeelden.",
        instructions: "Voer deze opdracht met uv uit in de map imaging/ om de gegevens voor dit practicum te reproduceren.",
        mean: "Gemiddelde",
        reproduce: "Probeer dit voorbeeld in Python", guide: "Lees de handleiding",
        maskHelp: "Maskers lezen", masks: "De witte pixels geven de geselecteerde gebieden in de annotatie en de voorspelling aan. Een zwart masker is leeg. De beeldnummering begint voor elk apparaat en elke periode opnieuw bij 1.",
        periods: ["Referentieperiode", "Huidige periode"],
        measures: ["Intensiteit", "Contrast", "Dice", "Geen overlap", "Vals alarm", "Beelden", "Personen"],
        missing: "Geen geschikte gevallen", single: "Slechts één periode",
        fields: ["Beeld", "Annotatie", "Voorspelling"],
        halves: ["Leeg", "Lichte helft", "Donkere helft", "Beide helften"],
        pixel: "Eerste lichte kolom",
        help: "Hoe lees ik deze cijfers?",
        definitions: "S/* omvat de hele locatie. De andere kolommen tonen de afzonderlijke apparaten. Binnen een groep telt elke persoon even zwaar mee. De Dice-score meet de overlap van de maskers op een schaal van 0 tot 1. De Dice-score en het aandeel zonder overlap gaan over positieve gevallen. Het aandeel met vals alarm gaat over negatieve gevallen. Een streepje betekent dat er geen geschikte gevallen zijn. Voor een vergelijking per apparaat zijn twee periodes nodig.",
    },
    de: {
        language: "Sprache",
        title: "Bildanalyse zum Ausprobieren",
        kicker: "32 Praxisaufgaben · Öffentliche Daten",
        steps: "Praxisaufgaben",
        step: "Aufgabe",
        correct: "Geschafft",
        missed: "Versuchen Sie es erneut",
        next: "Nächste Aufgabe",
        restart: "Neu beginnen",
        progress: "Abgeschlossen",
        check: "Prüfen",
        reset: "Aufgabe zurücksetzen",
        download: "Protokoll herunterladen",
        saveHint: "Das Protokoll enthält abgeschlossene Aufgaben. Beim Neuladen gehen Ihre Eingaben verloren.",
        credits: "Quellen und Lizenzen",
        live: "Versuch",
        metrics: "Beispielbericht",
        samples: "Testbilder",
        scope: "Gerät oder Standort",
        limit: "Zulässiger Dice-Rückgang",
        drop: "Gemessener Rückgang",
        review: "Prüfung nötig",
        yes: "Ja",
        no: "Nein",
        dark: "Dunkle Hälfte",
        bright: "Helle Hälfte",
        threshold: "Konfidenzschwelle",
        remove: "Bestätigte Falscherkennung ausschließen",
        count: "Erkennungen",
        tp: "Richtig",
        fp: "Überzählig",
        fn: "Übersehen",
        boxes: "Gestrichelte Rahmen zeigen die Annotationen. Durchgezogene Rahmen zeigen die simulierten Erkennungen.",
        field: "Mikroskopbild mit zwölf markierten Zellkernen",
        separate: "Getrennte Messreihen",
        unassigned: "Kein Gerät gewählt",
        clean: "Negative Bilder ohne Alarm",
        falseCount: "Negative Bilder mit Alarm",
        negatives: "Negative Bilder",
        rate: "Fehlalarmrate",
        none: "Nicht messbar",
        equal: "Gleiches Gewicht je Person",
        imageMean: "Gleiches Gewicht je Bild",
        shift: "Verschiebung nach rechts (px)",
        sky: "Große Himmelsfläche",
        cracks: "Feine Risse",
        overlay: "Rot zeigt die Referenz und Türkis die verschobene Maske. Weiße Bereiche zeigen die Überlappung.",
        train: "Training",
        candidate: "Kandidat für den Testsatz",
        files: "Identische Dateien",
        pixels: "Identische Pixel",
        orientations: "Übereinstimmung nach Neuausrichtung",
        seen: "Gespiegelte Kopie erkannt",
        synthetic: "Die Übungen verbinden öffentliche Daten mit Simulationen. Die Bewertungen, Vorhersagen und Entscheidungen der Standorte dienen der Veranschaulichung.",
        instructions: "Führen Sie diesen Befehl mit uv im Verzeichnis imaging/ aus, um die Daten der Aufgabe zu erzeugen.",
        mean: "Mittelwert",
        reproduce: "Dieses Beispiel in Python ausführen", guide: "Anleitung lesen",
        maskHelp: "Masken lesen", masks: "Weiße Pixel markieren die ausgewählten Bereiche in Annotation und Vorhersage. Eine schwarze Maske ist leer. Die Bildnummern beginnen für jedes Gerät und jeden Zeitraum wieder bei 1.",
        periods: ["Referenzzeitraum", "Aktueller Zeitraum"],
        measures: ["Intensität", "Kontrast", "Dice", "Keine Überlappung", "Fehlalarme", "Bilder", "Personen"],
        missing: "Keine geeigneten Fälle", single: "Nur ein Zeitraum",
        fields: ["Bild", "Annotation", "Vorhersage"],
        halves: ["Leer", "Helle Hälfte", "Dunkle Hälfte", "Beide Hälften"],
        pixel: "Erste helle Spalte",
        help: "Wie lese ich die Zahlen?",
        definitions: "S/* umfasst den gesamten Standort. Die übrigen Spalten zeigen die einzelnen Geräte. Innerhalb einer Gruppe zählt jede Person gleich viel. Der Dice-Wert misst die Überlappung der Masken auf einer Skala von 0 bis 1. Der Dice-Wert und der Anteil ohne Überlappung beziehen sich auf positive Fälle, die Fehlalarmrate auf negative Fälle. Ein Strich bedeutet, dass geeignete Fälle fehlen. Ein Gerätevergleich setzt zwei Zeiträume voraus.",
    },
};

const byId = id => document.getElementById(id);
for (const locale of Object.keys(copy)) {
    Object.assign(window.PRACTICAL_TEXT[locale], window.MORE_TEXT[locale], window.ADVANCED_TEXT[locale],
        window.AUDIT_TEXT[locale]);
}
const moreNames = Object.keys(window.MORE_TEXT.en);
const advancedNames = Object.keys(window.ADVANCED_TEXT.en);
const auditNames = Object.keys(window.AUDIT_TEXT.en);
const extraLabs = [...moreNames, ...advancedNames, ...auditNames];
const scenarios = [...Object.keys(window.DRIFT_DATA), ...extraLabs];
const labBooks = ["labs-1-8.html", "labs-9-16.html", "labs-17-24.html", "labs-25-32.html"];
let scenario, lang, labels, exercise;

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

const practical = {
    "false-alarm": "nuclei", disjoint: "masks", stable: "digits",
    ...Object.fromEntries(extraLabs.map(key => [key, key]))
};
const work = new Map();
let state, fmt, panel;

function command(name) {
    const lesson = practical[name] ? "practicals " + practical[name] : "drift_demo " + name;
    return "uv run --locked --only-group demo python -m benchmarks." + lesson;
}

function view(id) {
    panel = id;
    const groups = window.DRIFT_DATA[scenario] || [];
    document.querySelector(".views-lab").hidden = !groups.length;
    byId("metrics").hidden = !groups.length;
    byId("samples").hidden = !groups.some(g => g.samples);
    byId("live").hidden = !practical[scenario];
    for (const button of document.querySelectorAll(".views-lab button")) {
        button.setAttribute("aria-pressed", String(button.id === id));
    }
    const report = byId("report");
    if (id === "live") {
        report.replaceChildren(...experiment(scenario, state.values, labels, fmt));
    } else {
        report.replaceChildren(id === "samples" ? images(groups) : measurements(groups));
    }
    byId("help").textContent = id === "samples" ? labels.maskHelp : labels.help;
    byId("definitions").textContent = id === "samples" ? labels.masks : labels.definitions;
    byId("help").parentElement.hidden = id === "live";
}

function control(spec) {
    const {key, caption, options, max, step} = spec;
    const current = state.values[key];
    const label = element("label");
    label.htmlFor = key;
    label.append(element("span", caption));
    const input = element(options ? "select" : "input");
    input.id = key;
    if (options) {
        for (const [value, text] of options) input.add(new Option(text, value));
        input.value = current;
    } else if (max !== undefined) {
        input.type = "range";
        input.min = spec.min ?? 0;
        input.max = max;
        input.step = step;
        input.value = current;
        label.append(element("b", fmt(current)));
    } else {
        input.type = "checkbox";
        input.checked = current;
    }
    label.append(input);
    input.addEventListener("input", () => {
        if (input.type === "range") {
            state.values[key] = input.valueAsNumber;
            label.querySelector("b").textContent = fmt(input.valueAsNumber);
        } else {
            state.values[key] = options ? input.value : input.checked;
        }
        if (key === "candidate" && input.value === "mirror") state.values.seen = true;
        state.checked = false;
        if (practical[scenario]) view("live");
        update();
    });
    return label;
}

function update() {
    const result = measure(scenario, state.values, labels, fmt);
    state.done = Boolean(state.checked && result.ok);
    const results = byId("results");
    results.replaceChildren();
    for (const [caption, value] of result.rows) {
        const pair = element("div");
        pair.append(element("dt", caption), element("dd", value));
        results.append(pair);
    }
    if (scenario === "contrast") {
        const {low, high} = state.values;
        byId("bands").style.background = "linear-gradient(to right, rgb(" + [low, low, low] +
            ") 50%, rgb(" + [high, high, high] + ") 50%)";
    }
    const feedback = byId("feedback");
    feedback.replaceChildren();
    feedback.className = "";
    if (state.checked) {
        feedback.className = state.done ? "success" : "retry";
        feedback.append(element("strong", state.done ? labels.correct : labels.missed),
            element("p", exercise[state.done ? 3 : 2]));
    }
    const count = scenarios.filter(name => work.get(name)?.done).length;
    byId("score").textContent = labels.progress + "  " + count + " / " + scenarios.length;
    byId("download").disabled = count === 0;
    byId("restart").hidden = count !== scenarios.length;
    byId("cases").replaceChildren(...scenarios.map((name, i) => {
        const link = element("a", i + 1);
        const title = labels.step + " " + (i + 1) + " · " + window.PRACTICAL_TEXT[lang][name][0];
        link.href = "#" + lang + "/" + name;
        link.title = title;
        const done = work.get(name)?.done;
        link.setAttribute("aria-label", title + (done ? " · " + labels.correct : ""));
        if (done) link.className = "solved";
        if (scenario === name) link.setAttribute("aria-current", "step");
        return link;
    }));
    const i = scenarios.indexOf(scenario);
    const next = [...scenarios.slice(i + 1), ...scenarios.slice(0, i)].find(name => !work.get(name)?.done);
    byId("next").hidden = !next;
    if (next) byId("next").href = "#" + lang + "/" + next;
}

function notebook() {
    const lines = ["# AIMER2027 · " + labels.title, "", labels.synthetic, ""];
    scenarios.forEach((name, index) => {
        const record = work.get(name);
        if (!record?.done) return;
        const [title, goal, , explanation] = window.PRACTICAL_TEXT[lang][name];
        lines.push("## " + (index + 1) + ". " + title, "", goal, "");
        for (const {key, caption, options} of controlsFor(name, labels, fmt)) {
            const value = record.values[key];
            const display = options ? options.find(([k]) => k === value)[1] :
                typeof value === "boolean" ? (value ? labels.yes : labels.no) : fmt(value);
            lines.push("- " + caption + " · " + display);
        }
        for (const [key, value] of measure(name, record.values, labels, fmt).rows) {
            lines.push("- " + key + " · **" + value + "**");
        }
        lines.push("", explanation, "", "`" + command(name) + "`", "");
    });
    lines.push("[" + labels.credits + "](https://github.com/Smartappli/AIMER_2027/blob/main/docs/practical-data/SOURCES.txt)", "");
    const url = URL.createObjectURL(new Blob([lines.join("\n")], {type: "text/markdown;charset=utf-8"}));
    const link = element("a");
    link.href = url;
    link.download = "AIMER2027-" + lang + ".md";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function render() {
    const [locale, name] = location.hash.slice(1).split("/");
    const preferred = locale || navigator.language.split("-")[0];
    lang = Object.hasOwn(copy, preferred) ? preferred : "en";
    labels = {...copy[lang], more: moreLabels[lang], advanced: advancedLabels[lang], audit: auditLabels[lang]};
    fmt = new Intl.NumberFormat(lang, {maximumFractionDigits: 4}).format;
    const previous = scenario;
    scenario = scenarios.includes(name) ? name : scenarios[0];
    exercise = window.PRACTICAL_TEXT[lang][scenario];
    const controls = controlsFor(scenario, labels, fmt);
    if (!work.has(scenario)) {
        const values = Object.fromEntries(controls.map(c => [c.key, c.value]));
        work.set(scenario, {values, checked: false});
    }
    state = work.get(scenario);
    const folder = lang === "en" ? "" : lang + "/";
    document.documentElement.lang = lang;
    document.title = exercise[0] + " · AIMER2027";
    byId("home").href = folder + "index.html";
    const number = scenarios.indexOf(scenario) + 1;
    const series = Math.floor((number - 1) / 8);
    const guide = labBooks[series];
    const dataFolder = ["", "", "fieldwork/", "audit/"][series];
    byId("credits").href = "practical-data/" + dataFolder + "SOURCES.txt";
    byId("guide").href = folder + guide + "#lab-" + number;
    byId("languages").setAttribute("aria-label", labels.language);
    for (const link of byId("languages").children) {
        link.href = "#" + link.lang + "/" + scenario;
        link.setAttribute("aria-current", link.lang === lang ? "page" : "false");
    }
    byId("cases").setAttribute("aria-label", labels.steps);
    for (const id of ["kicker", "title", "metrics", "samples", "next", "live", "download", "saveHint",
        "check", "reset", "restart", "reproduce", "instructions", "guide", "credits"]) {
        byId(id).textContent = labels[id];
    }
    byId("step").textContent = labels.step + " " + number + " / " + scenarios.length;
    byId("question").textContent = exercise[0];
    byId("goal").textContent = exercise[1];
    if (previous !== scenario) byId("solution").open = false;
    byId("solution").querySelector("summary").textContent = labels.more.solution;
    byId("solution").querySelector("p").textContent = exercise[3];
    byId("command").textContent = command(scenario);
    byId("controls").replaceChildren(...controls.map(control));
    byId("bands").hidden = scenario !== "contrast";
    view(previous === scenario ? panel : practical[scenario] ? "live" : "metrics");
    update();
    document.querySelector("main").hidden = false;
    if (previous && previous !== scenario) byId("question").focus();
}

for (const button of document.querySelectorAll(".views-lab button")) {
    button.addEventListener("click", () => view(button.id));
}
byId("work").addEventListener("submit", event => {
    event.preventDefault();
    byId("solution").open = false;
    state.checked = true;
    update();
});
byId("download").addEventListener("click", notebook);
byId("reset").addEventListener("click", () => {
    byId("solution").open = false;
    work.delete(scenario);
    panel = practical[scenario] ? "live" : "metrics";
    render();
});
byId("restart").addEventListener("click", () => {
    byId("solution").open = false;
    work.clear();
    if (scenario !== scenarios[0]) {
        location.hash = lang + "/" + scenarios[0];
    } else {
        panel = "metrics";
        render();
        byId("question").focus();
    }
});
window.addEventListener("hashchange", render);
render();
