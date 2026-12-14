// Labs 17–24 use the same local reports as the Python commands.
const advancedLabels = {
    en: {
        original: "Original",
        decoded: "Decoded",
        mode: "Polarity",
        offset: "Offset",
        range: "Grey levels",
        error: "Mean absolute error",
        kidney: "Mouse kidney, middle slice",
        grid: "Grid",
        scan: "Image",
        mask: "Mask",
        spacing: "Spacing along x (µm)",
        origin: "Origin along x (µm)",
        last: "Last centre (µm)",
        aligned: "Same grid",
        area: "Foreground voxels",
        blocked: "Count withheld",
        cat: "Chelsea with the selected patch covered",
        cell: "Patch",
        fill: "Fill",
        zero: "Black",
        mean: "Channel means",
        drop: "Original minus masked",
        after: "Masked score",
        export: "Export",
        fingerprint: "Pair fingerprint",
        reference: "Reference",
        total: "White pixels",
        person: "Participant",
        activity: "Activity",
        walk: "Walking",
        sit: "Sitting",
        group: "Group",
        train: "Training",
        test: "Test",
        shared: "People in both groups",
        flowers: "Flowers",
        length: "Mean length (mm)",
        interval: "95% interval (mm)",
        width: "Width (mm)",
        threshold: "Threshold",
        factor: "Factor",
        rule: "Rule",
        protocol: "Protocol",
        hits: "Correct predictions",
        match: "Both identifiers match",
        choice: "Selection",
        terms: "Search terms",
        animal: "Animal",
        traits: "Traits",
        cosine: "Cosine",
        first: "Top result",
        feathers: "feathers",
        eggs: "eggs",
        milk: "milk",
        airborne: "flies",
        aquatic: "aquatic",
        predator: "predator",
        toothed: "teeth",
        fins: "fins",
        bass: "Bass",
        chicken: "Chicken",
        dolphin: "Dolphin",
        duck: "Duck",
        kiwi: "Kiwi",
        penguin: "Penguin"
    },
    fr: {
        original: "Original",
        decoded: "Décodage",
        mode: "Polarité",
        offset: "Décalage",
        range: "Niveaux de gris",
        error: "Erreur absolue moyenne",
        kidney: "Rein de souris, coupe centrale",
        grid: "Grille",
        scan: "Image",
        mask: "Masque",
        spacing: "Espacement en x (µm)",
        origin: "Origine en x (µm)",
        last: "Dernier centre (µm)",
        aligned: "Même grille",
        area: "Voxels du masque",
        blocked: "Comptage suspendu",
        cat: "Chelsea avec la case choisie masquée",
        cell: "Case",
        fill: "Remplissage",
        zero: "Noir",
        mean: "Moyenne de chaque canal",
        drop: "Avant moins après",
        after: "Score après masquage",
        export: "Export",
        fingerprint: "Empreinte des paires",
        reference: "Référence",
        total: "Pixels blancs",
        person: "Participant",
        activity: "Activité",
        walk: "Marche",
        sit: "Position assise",
        group: "Groupe",
        train: "Entraînement",
        test: "Test",
        shared: "Personnes en commun",
        flowers: "Fleurs",
        length: "Longueur moyenne (mm)",
        interval: "Intervalle à 95 % (mm)",
        width: "Largeur (mm)",
        threshold: "Seuil",
        factor: "Facteur",
        rule: "Règle",
        protocol: "Protocole",
        hits: "Prédictions justes",
        match: "Les deux identifiants concordent",
        choice: "Sélection",
        terms: "Termes de recherche",
        animal: "Animal",
        traits: "Caractères",
        cosine: "Cosinus",
        first: "Premier résultat",
        feathers: "plumes",
        eggs: "œufs",
        milk: "lait",
        airborne: "vole",
        aquatic: "aquatique",
        predator: "prédateur",
        toothed: "dents",
        fins: "nageoires",
        bass: "Bar",
        chicken: "Poule",
        dolphin: "Dauphin",
        duck: "Canard",
        kiwi: "Kiwi",
        penguin: "Manchot"
    },
    nl: {
        original: "Origineel",
        decoded: "Gedecodeerd",
        mode: "Polariteit",
        offset: "Offset",
        range: "Grijswaarden",
        error: "Gemiddelde absolute fout",
        kidney: "Muizennier, middelste doorsnede",
        grid: "Raster",
        scan: "Beeld",
        mask: "Masker",
        spacing: "Afstand langs x (µm)",
        origin: "Oorsprong op x (µm)",
        last: "Laatste centrum (µm)",
        aligned: "Zelfde raster",
        area: "Voorgrondvoxels",
        blocked: "Geen telling",
        cat: "Chelsea met het gekozen vak afgedekt",
        cell: "Vak",
        fill: "Vulling",
        zero: "Zwart",
        mean: "Kanaalgemiddelden",
        drop: "Voor min na",
        after: "Score na afdekking",
        export: "Uitvoer",
        fingerprint: "Vingerafdruk van de paren",
        reference: "Referentie",
        total: "Witte pixels",
        person: "Deelnemer",
        activity: "Activiteit",
        walk: "Lopen",
        sit: "Zitten",
        group: "Groep",
        train: "Training",
        test: "Test",
        shared: "Personen in beide groepen",
        flowers: "Bloemen",
        length: "Gemiddelde lengte (mm)",
        interval: "95%-interval (mm)",
        width: "Breedte (mm)",
        threshold: "Drempel",
        factor: "Factor",
        rule: "Regel",
        protocol: "Protocol",
        hits: "Juiste voorspellingen",
        match: "Beide codes gelijk",
        choice: "Keuze",
        terms: "Zoektermen",
        animal: "Dier",
        traits: "Kenmerken",
        cosine: "Cosinus",
        first: "Eerste resultaat",
        feathers: "veren",
        eggs: "eieren",
        milk: "melk",
        airborne: "vliegt",
        aquatic: "waterdier",
        predator: "roofdier",
        toothed: "tanden",
        fins: "vinnen",
        bass: "Baars",
        chicken: "Kip",
        dolphin: "Dolfijn",
        duck: "Eend",
        kiwi: "Kiwi",
        penguin: "Pinguïn"
    },
    de: {
        original: "Original",
        decoded: "Dekodiert",
        mode: "Polarität",
        offset: "Offset",
        range: "Grauwerte",
        error: "Mittlerer absoluter Fehler",
        kidney: "Mäuseniere, mittlerer Schnitt",
        grid: "Raster",
        scan: "Bild",
        mask: "Maske",
        spacing: "Abstand auf der x-Achse (µm)",
        origin: "Ursprung auf der x-Achse (µm)",
        last: "Letztes Zentrum (µm)",
        aligned: "Gleiches Raster",
        area: "Vordergrundvoxel",
        blocked: "Zählung entfällt",
        cat: "Chelsea mit abgedecktem Feld",
        cell: "Feld",
        fill: "Füllung",
        zero: "Schwarz",
        mean: "Kanalmittelwerte",
        drop: "Vorher minus nachher",
        after: "Wert nach Abdeckung",
        export: "Export",
        fingerprint: "Prüfsumme der Paare",
        reference: "Referenz",
        total: "Weiße Pixel",
        person: "Person",
        activity: "Aktivität",
        walk: "Gehen",
        sit: "Sitzen",
        group: "Gruppe",
        train: "Training",
        test: "Test",
        shared: "Personen in beiden Gruppen",
        flowers: "Blüten",
        length: "Mittlere Länge (mm)",
        interval: "95%-Intervall (mm)",
        width: "Breite (mm)",
        threshold: "Schwelle",
        factor: "Faktor",
        rule: "Regel",
        protocol: "Protokoll",
        hits: "Richtige Vorhersagen",
        match: "Beide Kennungen stimmen überein",
        choice: "Auswahl",
        terms: "Suchbegriffe",
        animal: "Tier",
        traits: "Merkmale",
        cosine: "Kosinus",
        first: "Erster Treffer",
        feathers: "Federn",
        eggs: "Eier",
        milk: "Milch",
        airborne: "flugfähig",
        aquatic: "Wassertier",
        predator: "Raubtier",
        toothed: "Zähne",
        fins: "Flossen",
        bass: "Barsch",
        chicken: "Huhn",
        dolphin: "Delfin",
        duck: "Ente",
        kiwi: "Kiwi",
        penguin: "Pinguin"
    }
};

function traitList(words, t) {
    return words.split(" ").map(key => t[key]).join(", ");
}

function advancedControls(name, t, fmt) {
    function choice(key, caption, keys, value, display = k => t[k] || k) {
        return {key, caption, value, options: keys.map(k => [k, display(k)])};
    }
    function numbers(key, keys, value) {
        return choice(key, t[key], keys.map(String), String(value), k => fmt(Number(k)));
    }
    const runs = window.EXAMPLES[name].runs;
    switch (name) {
        case "polarity":
            return [choice("mode", t.mode, ["MONOCHROME2", "MONOCHROME1"], "MONOCHROME2"),
                numbers("offset", [0, -255], 0)];
        case "geometry":
            return [numbers("spacing", [1.24, 2.48], 2.48), numbers("origin", [0, 24.8], 24.8)];
        case "occlusion":
            return [choice("fill", t.fill, Object.keys(runs), "zero"),
                numbers("cell", runs.zero.map((_, i) => i + 1), 1)];
        case "inventory":
            return [choice("export", t.export, Object.keys(runs), "A")];
        case "subjects":
            return [choice("subject3", t.person + " 3 · " + t.sit, ["train", "test"], "test"),
                choice("subject5", t.person + " 5 · " + t.sit, ["train", "test"], "train")];
        case "bootstrap":
            return [numbers("flowers", Object.keys(runs), 5)];
        case "protocol":
            return [numbers("threshold", [1.5, 2], 1.5), numbers("factor", [1, 2], 2)];
        case "search":
            return [choice("terms", t.terms, Object.keys(runs), Object.keys(runs)[0], k => traitList(k, t))];
    }
}

function advancedRun(name, v) {
    const runs = window.EXAMPLES[name].runs;
    switch (name) {
        case "polarity": return runs[v.mode + "/" + v.offset];
        case "geometry": return runs[v.spacing + "/" + v.origin];
        case "occlusion": return runs[v.fill][Number(v.cell) - 1];
        case "inventory": return runs[v.export];
        case "subjects": return runs[v.subject3 + "/" + v.subject5];
        case "bootstrap": return runs[v.flowers];
        case "protocol": return runs[v.threshold + "/" + v.factor];
        case "search": return runs[v.terms];
    }
}

function advancedMeasure(name, v, labels, fmt) {
    const t = labels.advanced;
    const data = window.EXAMPLES[name];
    const run = advancedRun(name, v);
    const yesNo = b => b ? labels.yes : labels.no;
    switch (name) {
        case "polarity":
            return {ok: run.mae === 0, rows: [[t.range, fmt(run.min) + " … " + fmt(run.max)],
                [t.error, fmt(run.mae)]]};
        case "geometry":
            return {ok: run.aligned, rows: [[t.aligned, yesNo(run.aligned)],
                [t.area, run.aligned ? fmt(run.area) : t.blocked]]};
        case "occlusion":
            return {ok: run === Math.min(...Object.values(data.runs).flat()),
                rows: [[t.drop, fmt(run)], [t.after, fmt(data.score - run)]]};
        case "inventory":
            return {ok: run.fingerprint !== data.runs.A.fingerprint,
                rows: [[t.total, fmt(run.class_counts[0])], [t.fingerprint, run.fingerprint.slice(0, 12)]]};
        case "subjects":
            return {ok: run.shared === 0 && run.train === run.test,
                rows: [[t.train + " / " + t.test, run.train + " / " + run.test], [t.shared, fmt(run.shared)]]};
        case "bootstrap":
            return {ok: run.width < 1 && !Object.entries(data.runs).some(([n, r]) =>
                Number(n) < Number(v.flowers) && r.width < 1),
                rows: [[t.length, fmt(run.mean)], [t.width, fmt(run.width)]]};
        case "protocol":
            return {ok: run.match, rows: [[t.hits, run.correct + " / " + data.size], [t.match, yesNo(run.match)]]};
        case "search":
            return {ok: run[0].animal === "penguin" && run[0].cosine > 0.9,
                rows: [[t.first, t[run[0].animal]], [t.cosine, fmt(run[0].cosine)]]};
    }
}

function labTable(headings, values) {
    const table = tableWithHeader(headings);
    for (const [title, ...cells] of values) {
        const row = rowWithTitle(table, title);
        for (const value of cells) row.insertCell().textContent = value;
    }
    return table;
}

function advancedExperiment(name, v, t, fmt) {
    const data = window.EXAMPLES[name];
    const run = advancedRun(name, v);
    const sample = (file, alt) => photo("fieldwork/" + file + ".png", alt);
    const pair = element("div", undefined, "mask-pair");
    switch (name) {
        case "polarity": {
            const decoded = sample("hrf", t.decoded);
            // Show the decoded range on an 8-bit display. Negative values clip to black.
            if (run.max < 0) decoded.style.filter = "brightness(0)";
            else if (v.mode === "MONOCHROME2") decoded.style.filter = "invert(1)";
            pair.append(element("strong", t.original), element("strong", t.decoded),
                sample("hrf", t.original), decoded);
            return [pair];
        }
        case "geometry": {
            const scan = sample("kidney-7", t.kidney);
            scan.className = "kidney-slice";
            return [scan, element("p", t.kidney + " · " + data.shape.join(" × ")),
                labTable([t.grid, t.origin, t.last], [
                    [t.scan, "0", fmt(data.runs["1.24/0"].last_x)],
                    [t.mask, fmt(Number(v.origin)), fmt(run.last_x)]
                ])];
        }
        case "occlusion": {
            const field = element("div", undefined, "field");
            const grid = element("div", undefined, "readings occlusions");
            const fill = v.fill === "zero" ? "black" : "rgb(" + data.mean_rgb.join(",") + ")";
            data.runs[v.fill].forEach((drop, i) => {
                const patch = element("div");
                if (i + 1 === Number(v.cell)) {
                    patch.className = "selected-patch";
                    patch.style.backgroundColor = fill;
                }
                patch.append(element("span", i + 1), element("span", fmt(drop)));
                grid.append(patch);
            });
            field.append(sample("cat", t.cat), grid);
            return [field, element("p", t.cell + " · " + t.drop),
                element("p", t.original + " = " + fmt(data.score))];
        }
        case "inventory": {
            pair.append(element("strong", t.scan), element("strong", t.mask));
            for (const [image, mask] of run.pairs) {
                pair.append(sample("field-" + image, t.scan + " " + image),
                    sample("mask-" + mask, t.mask + " " + mask));
            }
            return [pair, element("p", t.reference + " A · " + data.runs.A.fingerprint.slice(0, 12))];
        }
        case "subjects":
            return [labTable([t.person, t.activity, t.group], data.rows.map((r, i) =>
                [r.subject, r.activity === "1" ? t.walk : t.sit, t[run.roles[i]]]))];
        case "bootstrap": {
            const table = labTable([t.flowers, t.length, t.interval],
                Object.entries(data.runs).map(([n, r]) => [n, fmt(r.mean), fmt(r.low) + " … " + fmt(r.high)]));
            table.rows[Object.keys(data.runs).indexOf(v.flowers) + 1].className = "changed";
            return [table];
        }
        case "protocol": {
            const ref = data.runs[data.reference];
            return [labTable(["SHA-256", t.reference, t.choice], [
                [t.rule, ref.checkpoint_sha256.slice(0, 8), run.checkpoint_sha256.slice(0, 8)],
                [t.protocol, ref.protocol_sha256.slice(0, 8), run.protocol_sha256.slice(0, 8)]
            ])];
        }
        case "search":
            return [labTable([t.animal, t.traits, t.cosine], run.map(r =>
                [t[r.animal], traitList(data.traits[r.animal], t), fmt(r.cosine)]))];
    }
}
