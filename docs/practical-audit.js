// Labs 25–32. Each setting selects a measurement reproduced by benchmarks.practicals.
const auditLabels = {
    en: {
        threshold: "IoU threshold",
        kept: "Boxes kept",
        iou: "Middle pair IoU",
        coins: "Three coins from Pompeii",
        outline: "Solid lines mark retained detections. A dashed line marks a removed detection.",
        bird: "Eagle on a perch",
        birdCrop: "Crop with the proposed box",
        dx: "Subtract from x (px)",
        dy: "Subtract from y (px)",
        valid: "Inside crop",
        error: "Total offset error (px)",
        box: "Local box",
        variant: "Variant",
        ink: "Original digits",
        base: "Baseline",
        lost: "Digits losing all overlap",
        dice: "Mean Dice",
        band: "Band",
        centre: "Centre pixel",
        task: "Task",
        count: "Counting",
        classification: "Classification",
        segmentation: "Segmentation",
        annotated: "Usable labels",
        patch: "First patch",
        restore: "Rows restored",
        counts: "Class counts",
        points: "Largest gap (points)",
        accepted: "Within tolerance",
        divisor: "Divisor",
        maximum: "Maximum after division",
        rounding: "Maximum error (µdB)",
        rejected: "Out of range",
        values: "Input levels (dB)",
        row: "Row number",
        column: "Column number",
        hour: "Hour",
        casual: "Casual",
        registered: "Registered",
        total: "Total",
        value: "Value at these coordinates",
        confirmed: "Headers and value match",
        claim: "Claim (mpg)",
        excerpt: "Excerpt",
        passages: "Source records",
        status: "Evidence check",
        ambiguous: "Several matching records",
        unsupported: "Number missing",
        supported: "Unique record and number present"
    },
    fr: {
        threshold: "Seuil d’IoU",
        kept: "Cadres conservés",
        iou: "IoU des deux cadres centraux",
        coins: "Trois pièces de Pompéi",
        outline: "Les traits pleins montrent les détections conservées. Les pointillés indiquent une détection retirée.",
        bird: "Aigle sur un perchoir",
        birdCrop: "Recadrage et cadre proposé",
        dx: "À soustraire de x (px)",
        dy: "À soustraire de y (px)",
        valid: "Dans le recadrage",
        error: "Erreur cumulée en x et y (px)",
        box: "Cadre local",
        variant: "Variante",
        ink: "Chiffres d’origine",
        base: "Référence initiale",
        lost: "Chiffres sans recouvrement",
        dice: "Dice moyen",
        band: "Bande",
        centre: "Pixel central",
        task: "Tâche",
        count: "Comptage",
        classification: "Classification",
        segmentation: "Segmentation",
        annotated: "Étiquettes utilisables",
        patch: "Première fenêtre",
        restore: "Lignes rétablies",
        counts: "Effectifs par classe",
        points: "Écart maximal (points)",
        accepted: "Dans la tolérance",
        divisor: "Diviseur",
        maximum: "Maximum après division",
        rounding: "Erreur maximale (µdB)",
        rejected: "Hors plage",
        values: "Niveaux d’entrée (dB)",
        row: "Numéro de ligne",
        column: "Numéro de colonne",
        hour: "Heure",
        casual: "Occasionnels",
        registered: "Abonnés",
        total: "Total",
        value: "Valeur à ces coordonnées",
        confirmed: "En-têtes et valeur concordent",
        claim: "Valeur annoncée (mpg)",
        excerpt: "Extrait",
        passages: "Fiches sources",
        status: "Contrôle de la preuve",
        ambiguous: "Plusieurs fiches possibles",
        unsupported: "Chiffre absent",
        supported: "Fiche unique et chiffre présent"
    },
    nl: {
        threshold: "IoU-drempel",
        kept: "Behouden kaders",
        iou: "IoU van de middelste kaders",
        coins: "Drie munten uit Pompeï",
        outline: "Doorgetrokken lijnen tonen behouden detecties. Een stippellijn markeert een verwijderde detectie.",
        bird: "Arend op een zitstok",
        birdCrop: "Uitsnede met voorgesteld kader",
        dx: "Aftrekken van x (px)",
        dy: "Aftrekken van y (px)",
        valid: "Binnen de uitsnede",
        error: "Totale afwijking in x en y (px)",
        box: "Lokaal kader",
        variant: "Variant",
        ink: "Oorspronkelijke cijfers",
        base: "Uitgangswaarde",
        lost: "Cijfers zonder overlap",
        dice: "Gemiddelde Dice",
        band: "Band",
        centre: "Middelste pixel",
        task: "Taak",
        count: "Tellen",
        classification: "Classificatie",
        segmentation: "Segmentatie",
        annotated: "Bruikbare labels",
        patch: "Eerste venster",
        restore: "Herstelde rijen",
        counts: "Aantal per klasse",
        points: "Grootste verschil (punten)",
        accepted: "Binnen de grens",
        divisor: "Deler",
        maximum: "Maximum na deling",
        rounding: "Maximale fout (µdB)",
        rejected: "Buiten bereik",
        values: "Invoerwaarden (dB)",
        row: "Rijnummer",
        column: "Kolomnummer",
        hour: "Uur",
        casual: "Incidenteel",
        registered: "Geregistreerd",
        total: "Totaal",
        value: "Waarde op deze positie",
        confirmed: "Koppen en waarde kloppen",
        claim: "Bewering (mpg)",
        excerpt: "Fragment",
        passages: "Brongegevens",
        status: "Broncontrole",
        ambiguous: "Meerdere passende bronnen",
        unsupported: "Getal ontbreekt",
        supported: "Unieke bron met het getal"
    },
    de: {
        threshold: "IoU-Schwelle",
        kept: "Verbleibende Rahmen",
        iou: "IoU der mittleren Rahmen",
        coins: "Drei Münzen aus Pompeji",
        outline: "Durchgezogene Linien zeigen beibehaltene Treffer. Eine gestrichelte Linie markiert einen entfernten Treffer.",
        bird: "Adler auf einer Stange",
        birdCrop: "Ausschnitt mit vorgeschlagenem Rahmen",
        dx: "Von x abziehen (px)",
        dy: "Von y abziehen (px)",
        valid: "Im Ausschnitt",
        error: "Gesamtfehler in x und y (px)",
        box: "Lokaler Rahmen",
        variant: "Variante",
        ink: "Ursprüngliche Ziffern",
        base: "Ausgangswert",
        lost: "Ziffern ohne Überlappung",
        dice: "Mittlerer Dice-Wert",
        band: "Band",
        centre: "Mittleres Pixel",
        task: "Aufgabe",
        count: "Zählung",
        classification: "Klassifikation",
        segmentation: "Segmentierung",
        annotated: "Nutzbare Labels",
        patch: "Erster Ausschnitt",
        restore: "Ergänzte Zeilen",
        counts: "Anzahlen je Klasse",
        points: "Größte Abweichung (Punkte)",
        accepted: "Im Toleranzbereich",
        divisor: "Divisor",
        maximum: "Maximum nach Division",
        rounding: "Maximaler Fehler (µdB)",
        rejected: "Außerhalb des Bereichs",
        values: "Eingangswerte (dB)",
        row: "Zeilennummer",
        column: "Spaltennummer",
        hour: "Stunde",
        casual: "Gelegenheitskunden",
        registered: "Registrierte",
        total: "Gesamt",
        value: "Wert an dieser Stelle",
        confirmed: "Köpfe und Wert stimmen überein",
        claim: "Angabe (mpg)",
        excerpt: "Auszug",
        passages: "Quelldaten",
        status: "Belegprüfung",
        ambiguous: "Mehrere passende Einträge",
        unsupported: "Zahl fehlt",
        supported: "Eindeutiger Beleg mit Zahl"
    }
};

function auditControls(name, t, fmt) {
    const data = window.EXAMPLES[name];
    const keys = Object.keys(data.runs);
    function choice(key, values, value, display = id => t[id] || id) {
        return {key, caption: t[key], value, options: values.map(id => [id, display(id)])};
    }
    function numbers(key, values, value) {
        return choice(key, values.map(String), String(value), id => fmt(Number(id)));
    }
    switch (name) {
        case "stitch": return [numbers("threshold", keys, 0.8)];
        case "crop": return [numbers("dx", [0, 60, 80], 0), numbers("dy", [0, 60], 0)];
        case "paired": return [choice("variant", keys, "A")];
        case "target": return [choice("task", keys, "count"), numbers("band", [1, 2, 3, 4], 1)];
        case "balance": return [numbers("restore", keys, 0)];
        case "fixed": return [numbers("divisor", keys, 1)];
        case "cell": return [numbers("row", [2, 3, 4, 5], 5), numbers("column", [2, 3, 4], 4)];
        case "citation": return [choice("excerpt", Object.keys(data.quotes), "A"),
            numbers("claim", [15, 18], 15)];
    }
}

function auditRun(name, v) {
    const runs = window.EXAMPLES[name].runs;
    switch (name) {
        case "stitch": return runs[v.threshold];
        case "crop": return runs[v.dx + "/" + v.dy];
        case "paired": return runs[v.variant];
        case "target": return runs[v.task];
        case "balance": return runs[v.restore];
        case "fixed": return runs[v.divisor];
        case "cell": return runs[v.row + "/" + v.column];
        case "citation": return runs[v.excerpt + "/" + v.claim];
    }
}

function auditMeasure(name, v, labels, fmt) {
    const t = labels.audit;
    const data = window.EXAMPLES[name];
    const run = auditRun(name, v);
    const yesNo = b => b ? labels.yes : labels.no;
    switch (name) {
        case "stitch":
            return {ok: run.kept.length === 3 && !Object.entries(data.runs).some(([n, r]) =>
                Number(n) > Number(v.threshold) && r.kept.length === 3),
                rows: [[t.kept, fmt(run.kept.length)], [t.iou, fmt(data.iou)]]};
        case "crop":
            return {ok: run.valid && run.error === 0, rows: [
                [t.valid, yesNo(run.valid)], [t.error, fmt(run.error)]]};
        case "paired":
            return {ok: run.candidate > run.baseline && run.lost === 0, rows: [
                [t.dice, fmt(run.candidate)], [t.lost, fmt(run.lost)]]};
        case "target": {
            const centres = data.bands.map(b => b[4]);
            const selected = centres[Number(v.band) - 1];
            return {ok: run.ready && selected === Math.max(...centres),
                rows: [[t.annotated, run.annotated + " / " + data.classes.length], [t.centre, fmt(selected)]]};
        }
        case "balance":
            return {ok: run.accepted && !Object.entries(data.runs).some(([n, r]) =>
                Number(n) < Number(v.restore) && r.accepted),
                rows: [[t.points, fmt(run.points)], [t.accepted, yesNo(run.accepted)]]};
        case "fixed":
            return {ok: run.micro_error !== null && run.micro_error < 1,
                rows: [[t.maximum, fmt(run.maximum)], [t.rounding,
                    run.micro_error === null ? t.rejected : fmt(run.micro_error)]]};
        case "cell":
            return {ok: run.confirmed, rows: [[t.value, run.value], [t.confirmed, yesNo(run.confirmed)]]};
        case "citation":
            return {ok: run.status === "supported", rows: [
                [t.excerpt, data.quotes[v.excerpt]], [t.status, t[run.status]]]};
    }
}

function auditExperiment(name, v, t, fmt) {
    const data = window.EXAMPLES[name];
    const run = auditRun(name, v);
    const photoFor = (file, alt) => photo("audit/" + file + ".png", alt);
    function comparison(headers, values, selection) {
        const table = labTable(headers, values);
        table.rows[Object.keys(data.runs).indexOf(selection) + 1].className = "changed";
        return [table];
    }
    switch (name) {
        case "stitch": {
            const frame = element("div", undefined, "field");
            frame.append(photoFor("coins", t.coins));
            data.boxes.forEach((box, i) => outline(frame, {width: 180, height: 80}, box,
                run.kept.includes(i) ? "prediction" : "truth"));
            return [frame, element("p", t.outline)];
        }
        case "crop": {
            const pair = element("div", undefined, "mask-pair");
            const full = element("div", undefined, "field");
            const cut = element("div", undefined, "field eagle-crop");
            const [x, y, width, height] = data.crop;
            const cropImage = photoFor("eagle", t.birdCrop);
            cut.style.aspectRatio = width + " / " + height;
            cropImage.style.width = 100 * 320 / width + "%";
            cropImage.style.left = -100 * x / width + "%";
            cropImage.style.top = -100 * y / height + "%";
            full.append(photoFor("eagle", t.bird));
            cut.append(cropImage);
            outline(full, {width: 320, height: 354}, data.original, "prediction");
            outline(full, {width: 320, height: 354}, [x, y, x + width, y + height], "truth");
            outline(cut, {width, height}, run.box, "prediction");
            pair.append(full, cut);
            return [pair, element("p", t.box + " · (" + run.box.join(", ") + ")")];
        }
        case "paired": {
            const panel = element("div", undefined, "digit-strips");
            for (const [file, caption] of [["digits", t.ink], ["digits-base", t.base + " · " + fmt(run.baseline)],
                ["digits-" + v.variant.toLowerCase(), t.variant + " " + v.variant]]) {
                panel.append(element("p", caption), photoFor(file, caption));
            }
            return [panel];
        }
        case "target": {
            const pixels = data.bands[Number(v.band) - 1];
            const patch = element("div", undefined, "landsat");
            pixels.forEach((level, i) => {
                const pixel = element("div", fmt(level));
                pixel.style.backgroundColor = "rgb(" + [level, level, level].join(",") + ")";
                pixel.style.color = level < 118 ? "white" : "black";
                if (i === 4) pixel.className = "centre";
                patch.append(pixel);
            });
            return [element("p", t.patch + " · " + t.band + " " + v.band), patch,
                element("p", t.centre + " · " + fmt(pixels[4]))];
        }
        case "balance":
            return comparison([t.restore, t.counts, t.points],
                Object.entries(data.runs).map(([n, r]) => [n, r.counts.join(" / "), fmt(r.points)]), v.restore);
        case "fixed":
            return [element("p", t.values + " · " + data.values.map(fmt).join(" / ")),
                ...comparison([t.divisor, t.maximum, t.rounding], Object.entries(data.runs).map(([n, r]) =>
                    [n, fmt(r.maximum), r.micro_error === null ? t.rejected : fmt(r.micro_error)]), v.divisor)];
        case "cell": {
            const table = labTable([t.hour, t.casual, t.registered, t.total], data.rows.slice(1));
            table.rows[Number(v.row) - 1].cells[Number(v.column) - 1].className = "changed";
            return [table];
        }
        case "citation":
            return [labTable(["#", t.passages], data.passages.map((text, i) => [i + 1, text])),
                labTable(["#", t.excerpt], Object.entries(data.quotes))];
    }
}
