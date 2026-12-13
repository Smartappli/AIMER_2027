"use strict";

const moreLabels = {
    en: {
        solution: "Worked solution",
        plane: "Plane index",
        depth: "Depth in the stack",
        bright: "Pixels ≥ 128",
        cells: "Cell nuclei in a section of the cells3d volume",
        overlap: "Overlap (px)",
        tiles: "Tiles",
        full: "Tiles containing the whole target",
        galaxy: "Galaxy IC 1776",
        key: "Solid rectangle around the target. Dashed outlines mark the tiles.",
        offset: "Shift to the right (px)",
        cup: "Coffee cup with two boxes",
        boxKey: "Dashed line for the reference, solid line for the simulated detection.",
        reader: "Threshold for B",
        horse: "Horse silhouette",
        dispute: "Disputed tiles",
        positive: "Positive agreement",
        negative: "Negative agreement",
        gridKey: "Black area per tile. A or B alone marks a disagreement.",
        restored: "Restore the “window” label",
        added: "Add the labelled “grass” sample",
        annotated: "Labelled images",
        classes: "Classes present",
        category: "Class",
        colour: "Mean RGB",
        count: "Labels",
        absent: "Site to withdraw",
        none: "None",
        cap: "Cap site weights",
        site: "Island",
        raw: "Records used",
        weight: "Weight",
        share: "Share",
        active: "Active sites",
        largest: "Largest share",
        tolerance: "Tolerance (µg/m³)",
        quorum: "Alerts required",
        station: "Station",
        error: "Absolute error",
        alert: "Alert",
        alerts: "Alerts",
        quarantine: "Quarantine",
        forecast: "Beijing · 1 March 2013, 00:00 · Simulated forecast",
        local: "Selected terms",
        query: "Public query",
        empty: "Empty",
        blocked: "Blocked",
        microscope: "Fluorescence microscopy of cell nuclei"
    },
    fr: {
        solution: "Corrigé détaillé",
        plane: "Indice du plan",
        depth: "Profondeur dans la pile",
        bright: "Pixels ≥ 128",
        cells: "Noyaux cellulaires sur une coupe du volume cells3d",
        overlap: "Chevauchement (px)",
        tiles: "Tuiles",
        full: "Tuiles contenant toute la cible",
        galaxy: "Galaxie IC 1776",
        key: "Le rectangle plein délimite la cible. Les pointillés indiquent les tuiles.",
        offset: "Décalage à droite (px)",
        cup: "Tasse de café avec deux cadres",
        boxKey: "Le cadre pointillé sert de référence. Le trait plein indique la détection simulée.",
        reader: "Seuil de B",
        horse: "Silhouette de cheval",
        dispute: "Cases en désaccord",
        positive: "Accord positif",
        negative: "Accord négatif",
        gridKey: "Part de noir par case. La lettre A ou B seule indique un désaccord.",
        restored: "Rétablir l’étiquette « window »",
        added: "Ajouter l’exemple étiqueté « grass »",
        annotated: "Images étiquetées",
        classes: "Classes représentées",
        category: "Classe",
        colour: "RVB moyen",
        count: "Étiquettes",
        absent: "Site à retirer",
        none: "Aucun",
        cap: "Plafonner les poids des sites",
        site: "Île",
        raw: "Observations retenues",
        weight: "Poids",
        share: "Part",
        active: "Sites actifs",
        largest: "Part maximale",
        tolerance: "Tolérance (µg/m³)",
        quorum: "Alertes requises",
        station: "Station",
        error: "Écart absolu",
        alert: "Alerte",
        alerts: "Alertes",
        quarantine: "Quarantaine",
        forecast: "Pékin · 1er mars 2013 à 0 h · Prévision simulée",
        local: "Termes choisis",
        query: "Requête publique",
        empty: "Vide",
        blocked: "Bloquée",
        microscope: "Noyaux cellulaires en microscopie à fluorescence"
    },
    nl: {
        solution: "Uitwerking",
        plane: "Vlaknummer",
        depth: "Diepte in de stapel",
        bright: "Pixels ≥ 128",
        cells: "Celkernen in een doorsnede van cells3d",
        overlap: "Overlap (px)",
        tiles: "Tegels",
        full: "Tegels met de hele rechthoek",
        galaxy: "Sterrenstelsel IC 1776",
        key: "De volle lijn begrenst het doel. De stippellijnen tonen de tegels.",
        offset: "Verschuiving naar rechts (px)",
        cup: "Koffiekop met twee kaders",
        boxKey: "Het gestippelde kader is de referentie. De volle lijn toont de gesimuleerde detectie.",
        reader: "Drempel voor B",
        horse: "Silhouet van een paard",
        dispute: "Tegels met verschil",
        positive: "Positieve overeenstemming",
        negative: "Negatieve overeenstemming",
        gridKey: "Aandeel zwart per tegel. Alleen A of B geeft een verschil aan.",
        restored: "Zet het label ‘window’ terug",
        added: "Voeg het voorbeeld met label ‘grass’ toe",
        annotated: "Gelabelde beelden",
        classes: "Aanwezige klassen",
        category: "Klasse",
        colour: "Gemiddelde RGB",
        count: "Labels",
        absent: "Uit te sluiten locatie",
        none: "Geen",
        cap: "Beperk het gewicht per locatie",
        site: "Eiland",
        raw: "Gebruikte gegevens",
        weight: "Gewicht",
        share: "Aandeel",
        active: "Actieve locaties",
        largest: "Grootste aandeel",
        tolerance: "Tolerantie (µg/m³)",
        quorum: "Vereiste meldingen",
        station: "Meetstation",
        error: "Absolute fout",
        alert: "Melding",
        alerts: "Meldingen",
        quarantine: "Quarantaine",
        forecast: "Peking · 1 maart 2013, 00.00 uur · Gesimuleerde voorspelling",
        local: "Gekozen termen",
        query: "Openbare zoekopdracht",
        empty: "Leeg",
        blocked: "Geblokkeerd",
        microscope: "Celkernen onder de fluorescentiemicroscoop"
    },
    de: {
        solution: "Musterlösung",
        plane: "Ebenennummer",
        depth: "Tiefe im Stapel",
        bright: "Pixel ≥ 128",
        cells: "Zellkerne in einer Schnittebene von cells3d",
        overlap: "Überlappung (px)",
        tiles: "Kacheln",
        full: "Kacheln mit dem ganzen Zielbereich",
        galaxy: "Galaxie IC 1776",
        key: "Die durchgezogene Linie umrandet den Zielbereich. Gestrichelte Linien zeigen die Kacheln.",
        offset: "Verschiebung nach rechts (px)",
        cup: "Kaffeetasse mit zwei Rahmen",
        boxKey: "Der gestrichelte Rahmen zeigt die Referenz, der durchgezogene die simulierte Erkennung.",
        reader: "Schwelle für B",
        horse: "Silhouette eines Pferdes",
        dispute: "Strittige Felder",
        positive: "Positive Übereinstimmung",
        negative: "Negative Übereinstimmung",
        gridKey: "Schwarzanteil pro Feld. Ein einzelnes A oder B zeigt einen Unterschied.",
        restored: "Label „window“ wiederherstellen",
        added: "Beispiel mit Label „grass“ hinzufügen",
        annotated: "Beschriftete Bilder",
        classes: "Vertretene Klassen",
        category: "Klasse",
        colour: "Mittlerer RGB-Wert",
        count: "Labels",
        absent: "Standort ausschließen",
        none: "Keiner",
        cap: "Gewichte begrenzen",
        site: "Insel",
        raw: "Datensätze",
        weight: "Gewicht",
        share: "Anteil",
        active: "Aktive Standorte",
        largest: "Größter Anteil",
        tolerance: "Toleranz (µg/m³)",
        quorum: "Erforderliche Warnungen",
        station: "Station",
        error: "Absoluter Fehler",
        alert: "Warnung",
        alerts: "Warnungen",
        quarantine: "Quarantäne",
        forecast: "Peking · 1. März 2013, 00 Uhr · Simulierte Prognose",
        local: "Ausgewählte Begriffe",
        query: "Öffentliche Suchanfrage",
        empty: "Leer",
        blocked: "Gesperrt",
        microscope: "Zellkerne in der Fluoreszenzmikroskopie"
    }
};

// Read the same settings and measurements as the Python walkthroughs.
function moreControls(name, t) {
    const data = window.EXAMPLES[name];
    const slider = key => ({
        key, caption: t[key], value: data.runs[0][key],
        max: data.runs.at(-1)[key], step: data.runs[1][key] - data.runs[0][key]
    });
    const check = key => ({key, value: false, caption: t[key]});
    switch (name) {
        case "planes": return [slider("plane")];
        case "tiles": return [slider("overlap")];
        case "boxes": return [slider("offset")];
        case "agreement":
            return [{key: "reader", caption: t.reader, value: "20",
                options: data.runs.map(r => [String(r.threshold), r.threshold + " %"])}];
        case "coverage": return [check("restored"), check("added")];
        case "federated":
            return [{key: "absent", caption: t.absent, value: "",
                options: [["", t.none], ...data.sites.map(s => [s, s])]}, check("cap")];
        case "quorum":
            return [{key: "tolerance", caption: t.tolerance, value: 0,
                max: data.runs.at(-1).tolerance, step: 1},
                {key: "quorum", caption: t.quorum, value: "3", options: [["2", "2"], ["3", "3"]]}];
        case "topic":
            return data.terms.map(term => ({
                key: term === "ALPHA_17" ? "internal" : term, caption: term, value: term !== "segmentation"
            }));
    }
}

function selectedRun(name, v) {
    const {runs, terms} = window.EXAMPLES[name];
    switch (name) {
        case "planes": return runs.find(r => r.plane === v.plane);
        case "tiles": return runs.find(r => r.overlap === v.overlap);
        case "boxes": return runs.find(r => r.offset === v.offset);
        case "agreement": return runs.find(r => r.threshold === Number(v.reader));
        case "coverage": return runs.find(r => r.restored === v.restored && r.added === v.added);
        case "federated": return runs.find(r => (r.absent ?? "") === v.absent);
        case "quorum": return runs.find(r => r.tolerance === v.tolerance && r.quorum === Number(v.quorum));
        case "topic": {
            const local = terms.filter(term => term === "ALPHA_17" ? v.internal : v[term]).join(" ");
            return runs.find(r => r.local === local);
        }
    }
}

function shares(weights) {
    const sum = weights.reduce((a, b) => a + b);
    return weights.map(w => w / sum);
}

function moreMeasure(name, v, labels, fmt) {
    const t = labels.more;
    const yesNo = flag => flag ? labels.yes : labels.no;
    const data = window.EXAMPLES[name];
    const run = selectedRun(name, v);
    switch (name) {
        case "planes":
            return {ok: run.bright === Math.max(...data.runs.map(r => r.bright)),
                rows: [[t.depth, run.z], [t.bright, fmt(run.bright)]]};
        case "tiles":
            return {ok: run === data.runs.find(r => r.covering.length),
                rows: [[t.tiles, run.boxes.length], [t.full, run.covering.length]]};
        case "boxes":
            return {ok: run === data.runs.findLast(r => r.match50 && !r.match75),
                rows: [["IoU", fmt(run.iou)], ["IoU ≥ " + fmt(0.5), yesNo(run.match50)],
                    ["IoU ≥ " + fmt(0.75), yesNo(run.match75)]]};
        case "agreement": {
            const disputed = run.aOnly + run.bOnly;
            return {ok: disputed === 1,
                rows: [[t.dispute, disputed], ["κ (Cohen)", fmt(run.kappa)],
                    [t.positive, fmt(run.positive)], [t.negative, fmt(run.negative)]]};
        }
        case "coverage": {
            const present = run.counts.filter(Boolean).length;
            return {ok: run.status === "ready" && present === data.classes.length,
                rows: [[t.annotated, run.annotated + " / " + run.images],
                    [t.classes, present + " / " + data.classes.length]]};
        }
        case "federated": {
            const active = shares(v.cap ? run.capped : run.raw).filter(Boolean);
            const largest = Math.max(...active);
            return {ok: active.length === 2 && largest === 0.5,
                rows: [[t.active, active.length], [t.largest, fmt(100 * largest) + " %"]]};
        }
        case "quorum":
            return {ok: run === data.runs.findLast(r => r.voters.length === 2 && r.decision === "quarantine"),
                rows: [[t.alerts, run.voters.length], [t.quarantine, yesNo(run.decision === "quarantine")]]};
        case "topic":
            return {ok: run.public === "microscopy nuclei segmentation",
                rows: [[t.local, run.local || t.empty], [t.query, run.public || (run.local ? t.blocked : t.empty)]]};
    }
}

function outline(frame, data, [left, top, right, bottom], className) {
    const rect = element("i", undefined, className);
    rect.style.left = 100 * left / data.width + "%";
    rect.style.top = 100 * top / data.height + "%";
    rect.style.width = 100 * (right - left) / data.width + "%";
    rect.style.height = 100 * (bottom - top) / data.height + "%";
    frame.append(rect);
}

function hubbleCredit() {
    const credit = element("p");
    const source = element("a", "ESA/Hubble & NASA, A. Filippenko");
    source.href = "https://esahubble.org/images/potw2336a/";
    const licence = element("a", "CC BY 4.0");
    licence.href = "https://creativecommons.org/licenses/by/4.0/";
    credit.append(source, " · ", licence);
    return credit;
}

function moreExperiment(name, v, labels, fmt) {
    const t = labels.more;
    const data = window.EXAMPLES[name];
    const run = selectedRun(name, v);
    const frame = element("div", undefined, "field");
    switch (name) {
        case "planes":
            return [photo(run.file, t.cells + " · Z = " + run.z), element("p", "cells3d · Z = " + run.z)];
        case "tiles":
            frame.append(photo(data.file, t.galaxy));
            run.boxes.forEach((rect, index) => {
                outline(frame, data, rect, run.covering.includes(index) ? "tile covering" : "tile");
            });
            outline(frame, data, data.target, "target");
            return [frame, element("p", t.key), hubbleCredit()];
        case "boxes":
            frame.append(photo(data.image, t.cup));
            outline(frame, data, data.reference, "truth");
            outline(frame, data, run.box, "prediction");
            return [frame, element("p", t.boxKey)];
        case "agreement": {
            frame.append(photo(data.image, t.horse));
            const grid = element("div", undefined, "readings");
            grid.style.gridTemplateColumns = "repeat(" + data.columns + ", 1fr)";
            data.coverage.forEach((fraction, index) => {
                const a = data.a[index], b = run.b[index];
                const cell = element("div", undefined, a !== b ? "disputed" : "");
                const pair = (a ? "A" : "") + (b ? "B" : "") || "−";
                cell.append(element("span", (index + 1) + " · " + pair),
                    element("span", fmt(Math.round(1000 * fraction) / 10) + " %"));
                grid.append(cell);
            });
            frame.append(grid);
            return [frame, element("p", t.gridKey)];
        }
        case "coverage": {
            const table = tableWithHeader([t.category, t.colour, t.count]);
            data.classes.forEach((category, i) => {
                const row = rowWithTitle(table, category);
                const colour = element("span", undefined, "swatch");
                colour.style.backgroundColor = "rgb(" + data.rgb[i].join(",") + ")";
                row.insertCell().append(colour, data.rgb[i].join(", "));
                row.insertCell().textContent = run.counts[i];
                if (!run.counts[i]) row.className = "changed";
            });
            return [table];
        }
        case "federated": {
            const table = tableWithHeader([t.site, t.raw, t.weight, t.share]);
            const weights = v.cap ? run.capped : run.raw;
            shares(weights).forEach((portion, i) => {
                const row = rowWithTitle(table, data.sites[i]);
                row.insertCell().textContent = run.raw[i];
                row.insertCell().textContent = weights[i];
                const bar = element("meter");
                bar.value = portion;
                bar.setAttribute("aria-hidden", "true");
                row.insertCell().append(fmt(100 * portion) + " %", bar);
            });
            return [table];
        }
        case "quorum": {
            const table = tableWithHeader([t.station, "PM₂.₅", t.error, t.alert]);
            table.createCaption().textContent = t.forecast + " · " + data.prediction + " µg/m³";
            for (const {name, observed} of data.stations) {
                const row = rowWithTitle(table, name);
                row.insertCell().textContent = observed;
                row.insertCell().textContent = Math.abs(observed - data.prediction);
                row.insertCell().textContent = run.voters.includes(name) ? labels.yes : labels.no;
                if (run.voters.includes(name)) row.className = "changed";
            }
            return [table];
        }
        case "topic":
            return [photo(data.image, t.microscope), element("p", "David Root · CellProfiler · CC0")];
    }
}
