"use strict";

// Each control has a stable key and an initial value. Display text can change
// language without changing a selection or the recorded measurements.
function controlsFor(name, t, fmt) {
    if (auditNames.includes(name)) return auditControls(name, t.audit, fmt);
    if (advancedNames.includes(name)) return advancedControls(name, t.advanced, fmt);
    if (moreNames.includes(name)) return moreControls(name, t.more);
    const range = (key, caption, value, max, step = 1) => ({key, caption, value, max, step});
    const select = (key, caption, options) => ({key, caption, value: options[0][0], options});
    const ids = [["", t.unassigned], ["old", "S/old"], ["new", "S/new"]];
    switch (name) {
        case "swap":
            return [select("scope", t.scope, [["*", "S/*"], ["A", "S/A"], ["B", "S/B"]]),
                range("limit", t.limit, 1, 1, 0.1)];
        case "contrast":
            return [range("low", t.dark, 50, 60, 10), {...range("high", t.bright, 70, 120, 10), min: 60}];
        case "false-alarm":
            return [select("threshold", t.threshold, [0.6, 0.4, 0.8].map(x => [String(x), fmt(x)])),
                {key: "remove", caption: t.remove, value: false}];
        case "replacement":
            return [select("before", t.periods[0], ids), select("after", t.periods[1], ids)];
        case "missing":
            return [range("clean", t.clean, 0, 10), range("alarms", t.falseCount, 0, 10)];
        case "weights":
            return [10, 30, 80].map(x => select("p" + x, t.measures[0] + " " + x,
                [["", "—"], ["1", "P1"], ["2", "P2"]]));
        case "disjoint":
            return [range("shift", t.shift, 0, 8)];
        case "stable":
            return [select("candidate", t.candidate, [["copy", "A.png"], ["recode", "B.bmp"],
                ["mirror", "C.png"], ["fresh", "D.png"]])];
    }
}

function measure(name, v, t, fmt) {
    if (auditNames.includes(name)) return auditMeasure(name, v, t, fmt);
    if (advancedNames.includes(name)) return advancedMeasure(name, v, t, fmt);
    if (moreNames.includes(name)) return moreMeasure(name, v, t, fmt);
    const yes = value => value ? t.yes : t.no;
    const groups = window.DRIFT_DATA[name];
    const {digits, nuclei, masks} = window.EXAMPLES;
    switch (name) {
        case "swap": {
            const [a, b] = groups.find(g => (g.device || "*") === v.scope).dice;
            const loss = Math.max(0, a - b);
            return {ok: loss > v.limit, rows: [["Dice", fmt(a) + " → " + fmt(b)],
                [t.drop, fmt(loss)], [t.review, yes(loss > v.limit)]]};
        }
        case "contrast": {
            const mean = (v.low + v.high) / 2;
            const contrast = Math.abs(v.high - v.low) / 2;
            return {ok: v.low < v.high && mean === groups[0].intensity[0] && contrast === groups[0].contrast[0],
                rows: [[t.mean, fmt(mean)], [t.measures[1], fmt(contrast)]]};
        }
        case "false-alarm": {
            const run = nuclei.runs.find(r => r.threshold === Number(v.threshold) && r.remove === v.remove);
            return {ok: !run.fp && !run.fn, rows: ["count", "tp", "fp", "fn"].map(k => [t[k], run[k]])};
        }
        case "replacement": {
            const periods = [v.before, v.after];
            const rows = periods.map((device, i) => {
                const group = groups.find(g => g.device === device);
                return [t.periods[i] + " · " + t.measures[5], group ? group.cases[i] : "—"];
            });
            const separate = v.before && v.after && v.before !== v.after;
            return {ok: separate && rows.every(([, n]) => n > 0),
                rows: [...rows, [t.separate, yes(separate)]]};
        }
        case "missing": {
            const total = v.clean + v.alarms;
            return {ok: total === 4 && v.alarms === 1,
                rows: [[t.negatives, total], [t.rate, total ? fmt(100 * v.alarms / total) + " %" : t.none]]};
        }
        case "weights": {
            const images = [10, 30, 80];
            const means = ["1", "2"].map(person => {
                const values = images.filter(x => v["p" + x] === person);
                return values.length ? values.reduce((a, b) => a + b) / values.length : null;
            });
            const ready = v.p10 && v.p30 && v.p80 && !means.includes(null);
            return {ok: v.p10 === "1" && v.p30 === "1" && v.p80 === "2",
                rows: [...means.map((x, i) => ["P" + (i + 1), x === null ? "—" : fmt(x)]),
                    [t.equal, ready ? fmt((means[0] + means[1]) / 2) : "—"], [t.imageMean, fmt(images.reduce((a, b) => a + b) / images.length)]]};
        }
        case "disjoint": {
            const first = masks.cracks.findIndex((score, i) => score < 0.5 && masks.sky[i] > 0.95);
            return {ok: v.shift === first, rows: [["Dice · SkyFinder", fmt(masks.sky[v.shift])],
                ["Dice · NCCD-PF", fmt(masks.cracks[v.shift])]]};
        }
        case "stable": {
            const run = digits.runs.find(r => r.kind === v.candidate);
            return {ok: v.seen && !run.orientations, rows: [[t.files, run.files], [t.pixels, run.pixels],
                [t.orientations, run.orientations], [t.seen, yes(v.seen)]]};
        }
    }
}

function photo(name, alt) {
    const image = element("img");
    image.src = "practical-data/" + name;
    image.alt = alt;
    return image;
}

function detections(v, t) {
    const data = window.EXAMPLES.nuclei;
    const frame = element("div", undefined, "field");
    frame.append(photo("nuclei.png", t.field));
    function box([left, top, right, bottom], className) {
        const node = element("i", undefined, className);
        node.style.left = left / 696 * 100 + "%";
        node.style.top = top / 520 * 100 + "%";
        node.style.width = (right - left) / 696 * 100 + "%";
        node.style.height = (bottom - top) / 520 * 100 + "%";
        frame.append(node);
    }
    data.boxes.forEach((rect, i) => {
        if (data.scores[i] >= Number(v.threshold)) box(rect, "prediction");
        box(rect, "truth");
    });
    if (!v.remove && Number(v.threshold) <= data.artifactScore) box(data.artifact, "prediction");
    return [element("strong", "BBBC039v1"), frame, element("p", t.boxes)];
}

function maskPair(scene, shift, width, description) {
    const panel = element("div", undefined, "mask-pair");
    const overlay = element("div", undefined, "overlay");
    for (const [layer, offset] of [["truth", 0], ["prediction", shift]]) {
        const tint = element("div", undefined, layer);
        tint.append(photo(scene + "-mask.png", ""));
        tint.style.transform = "translateX(" + offset / width * 100 + "%)";
        overlay.append(tint);
    }
    panel.append(photo(scene + ".jpg", description), overlay);
    return panel;
}

function digit(values, flip, alt) {
    const canvas = element("canvas");
    canvas.width = canvas.height = 8;
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", alt);
    const ctx = canvas.getContext("2d");
    values.forEach((ink, i) => {
        ctx.fillStyle = "rgba(18,63,56," + ink / 16 + ")";
        ctx.fillRect(flip ? 7 - i % 8 : i % 8, Math.floor(i / 8), 1, 1);
    });
    return canvas;
}

function experiment(name, v, t, fmt) {
    if (auditNames.includes(name)) return auditExperiment(name, v, t.audit, fmt);
    if (advancedNames.includes(name)) return advancedExperiment(name, v, t.advanced, fmt);
    if (moreNames.includes(name)) return moreExperiment(name, v, t, fmt);
    switch (name) {
        case "false-alarm":
            return detections(v, t);
        case "disjoint":
            return [element("strong", "SkyFinder · 640 × 480"), maskPair("sky", v.shift, 640, t.sky),
                element("strong", "NCCD-PF · 224 × 224"), maskPair("cracks", v.shift, 224, t.cracks),
                element("p", t.overlay)];
        case "stable": {
            const {train, test} = window.EXAMPLES.digits;
            const pair = element("div", undefined, "digits");
            const fresh = v.candidate === "fresh";
            pair.append(element("strong", t.train), element("strong", t.candidate),
                digit(train, false, t.train), digit(fresh ? test : train, v.candidate === "mirror", t.candidate));
            return [element("strong", "UCI · Optical Recognition of Handwritten Digits"), pair];
        }
    }
}
